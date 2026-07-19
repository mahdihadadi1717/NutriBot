# bot.py
# NutriBot | Telegram Nutrition Assistant
# Collects age, height, weight, gender, activity level and a goal, then
# returns a BMI/calorie/water breakdown plus a rotating 3-day meal plan.

import os
from datetime import datetime

import telebot
from telebot import types
from dotenv import load_dotenv

import database
import keyboards
from data import MEAL_PLANS, PLAN_TITLES
from calculations import (
    ACTIVITY_LEVELS, GOALS, DIET_TYPES, GENDERS,
    calculate_bmi, classify_bmi, calculate_bmr, calculate_tdee,
    apply_goal, calculate_water_liters, calculate_macros,
    calculate_ideal_weight_range,
)

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN تنظیم نشده است. آن را در فایل .env قرار دهید.")

bot = telebot.TeleBot(BOT_TOKEN)
database.init_db()

# In-memory scratch space for conversations that are currently in progress.
# Finished results are written to SQLite, so a restart only loses an
# unfinished conversation, not the user's history.
sessions: dict[int, dict] = {}


# ─── Small helpers ─────────────────────────────────────────────────────────

def is_cancel(text: str | None) -> bool:
    return bool(text) and text.strip() == keyboards.BTN_CANCEL


def cancel_flow(chat_id: int) -> None:
    sessions.pop(chat_id, None)
    bot.send_message(chat_id, "❌ عملیات لغو شد.", reply_markup=keyboards.main_menu())


def build_meal_section(plan_key: str, diet: str, day: int) -> str:
    plan = MEAL_PLANS[plan_key][diet][day]
    header = f"*{PLAN_TITLES[plan_key]}*\n_روز {day} از ۳ · {DIET_TYPES[diet]}_"
    body = "\n\n".join([plan["breakfast"], plan["snack1"], plan["lunch"], plan["snack2"], plan["dinner"]])
    return f"{header}\n\n{body}"


def build_result_text(chat_id: int, first_name: str) -> str:
    p = sessions[chat_id]
    bmi = calculate_bmi(p["weight"], p["height"])
    status, emoji, plan_key = classify_bmi(bmi)
    bmr = calculate_bmr(p["gender"], p["weight"], p["height"], p["age"])
    tdee = calculate_tdee(bmr, p["activity"])
    calories = apply_goal(tdee, p["goal"])
    water = calculate_water_liters(p["weight"], p["activity"])
    macros = calculate_macros(calories, p["weight"], p["goal"])
    low, high = calculate_ideal_weight_range(p["height"])

    p.update({"plan_key": plan_key, "day": 1, "bmi": bmi, "bmi_status": status, "calories": calories, "water": water})

    database.save_analysis(chat_id, first_name, {
        "gender": p["gender"], "age": p["age"], "height": p["height"], "weight": p["weight"],
        "activity": p["activity"], "goal": p["goal"], "diet": p["diet"],
        "bmi": bmi, "bmi_status": status, "bmi_category": plan_key,
        "calories": round(calories), "water": water,
    })

    text = (
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 *نتایج آنالیز تغذیه‌ای*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👤 {GENDERS[p['gender']]} · {p['age']} سال · {p['height']} سانتی‌متر · {p['weight']} کیلوگرم\n\n"
        f"🔢 شاخص توده بدنی (BMI): *{bmi}*  —  {emoji} {status}\n"
        f"📏 محدوده وزن ایده‌آل برای قدتان: *{low} تا {high}* کیلوگرم\n\n"
        f"🔥 کالری مورد نیاز روزانه (با احتساب هدف): *{round(calories)}* کیلوکالری\n"
        f"🥩 پروتئین: {macros['protein']} گرم  ·  🍞 کربوهیدرات: {macros['carbs']} گرم  ·  🥑 چربی: {macros['fat']} گرم\n"
        f"💧 آب پیشنهادی روزانه: *{water}* لیتر\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{build_meal_section(plan_key, p['diet'], 1)}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⚕️ _این برنامه صرفاً پیشنهادی است و جایگزین مشاوره پزشک یا متخصص تغذیه نمی‌شود._"
    )
    return text


def show_history(chat_id: int) -> None:
    rows = database.get_history(chat_id, limit=5)
    if not rows:
        bot.send_message(chat_id, "هنوز هیچ آنالیزی ثبت نشده است.\nبرای شروع، از دکمه «📊 آنالیز بدنی و برنامه غذایی» استفاده کنید.")
        return

    lines = ["📋 *۵ آنالیز اخیر شما:*\n"]
    for row in rows:
        dt = datetime.fromisoformat(row["created_at"]).strftime("%Y/%m/%d - %H:%M")
        lines.append(
            f"📅 {dt}\n"
            f"BMI: {row['bmi']} ({row['bmi_status']}) · کالری هدف: {round(row['calories'])} · آب: {row['water']} لیتر"
        )
    bot.send_message(chat_id, "\n\n".join(lines), parse_mode="Markdown")


# ─── Entry points: /start & main menu buttons ──────────────────────────────

@bot.message_handler(commands=["start"])
def handle_start(message: types.Message) -> None:
    sessions.pop(message.chat.id, None)
    welcome = (
        "🥦 *به NutriBot خوش آمدید!*\n\n"
        "دستیار تغذیه شما اینجاست. با چند سؤال ساده:\n\n"
        "✔️ شاخص توده بدنی (BMI) و محدوده وزن ایده‌آل شما را محاسبه می‌کنم\n"
        "✔️ نیاز کالری و آب روزانه‌تان را بر اساس هدف شما تعیین می‌کنم\n"
        "✔️ یک برنامه غذایی ۳ روزه متناسب با شرایط شما پیشنهاد می‌دهم\n\n"
        "از منوی پایین صفحه شروع کنید 👇"
    )
    bot.send_message(message.chat.id, welcome, parse_mode="Markdown", reply_markup=keyboards.main_menu())


@bot.message_handler(commands=["cancel"])
def handle_cancel_command(message: types.Message) -> None:
    cancel_flow(message.chat.id)


@bot.message_handler(commands=["help"])
@bot.message_handler(func=lambda m: m.text == keyboards.BTN_HELP)
def handle_help(message: types.Message) -> None:
    help_text = (
        "❓ *راهنمای NutriBot*\n\n"
        "📊 *آنالیز بدنی و برنامه غذایی* — جنسیت، سن، قد، وزن، سطح فعالیت، هدف و "
        "نوع رژیم را می‌پرسم و در پایان BMI، کالری، ماکروها، آب مورد نیاز و یک "
        "برنامه غذایی ۳ روزه به شما می‌دهم.\n\n"
        "💧 *نیاز آبی روزانه* — یک محاسبه سریع، مستقل از آنالیز کامل.\n\n"
        "📋 *سابقه من* — نمایش آنالیز‌های قبلی شما.\n\n"
        "📌 در هر مرحله از تایپ، با دکمه «❌ انصراف» می‌توانید فرآیند را متوقف کنید.\n\n"
        "⚕️ _نتایج این ربات جنبه آموزشی دارد و جایگزین مشاوره پزشک یا متخصص تغذیه نیست._"
    )
    bot.send_message(message.chat.id, help_text, parse_mode="Markdown")


@bot.message_handler(func=lambda m: m.text == keyboards.BTN_ABOUT)
def handle_about(message: types.Message) -> None:
    about_text = (
        "ℹ️ *درباره NutriBot*\n\n"
        "این ربات از فرمول Mifflin-St Jeor برای محاسبه متابولیسم پایه (BMR) و "
        "ضریب فعالیت بدنی برای محاسبه نیاز کالری روزانه (TDEE) استفاده می‌کند. "
        "برنامه‌های غذایی بر اساس دسته‌بندی BMI و نوع رژیم انتخابی شما تنظیم شده‌اند.\n\n"
        "⚕️ _تمام محاسبات و برنامه‌های ارائه‌شده جنبه آموزشی و عمومی دارند و برای "
        "شرایط خاص پزشکی (بارداری، بیماری‌های خاص و...) جایگزین ویزیت متخصص تغذیه "
        "یا پزشک نمی‌شوند._"
    )
    bot.send_message(message.chat.id, about_text, parse_mode="Markdown")


@bot.message_handler(func=lambda m: m.text == keyboards.BTN_HISTORY)
def handle_history_button(message: types.Message) -> None:
    show_history(message.chat.id)


@bot.message_handler(func=lambda m: m.text == keyboards.BTN_ANALYZE)
def handle_analyze_button(message: types.Message) -> None:
    start_profile_flow(message.chat.id)


def start_profile_flow(chat_id: int) -> None:
    sessions[chat_id] = {}
    bot.send_message(chat_id, "برای شروع، جنسیت خود را انتخاب کنید:", reply_markup=keyboards.gender_keyboard())


@bot.message_handler(func=lambda m: m.text == keyboards.BTN_WATER)
def handle_water_button(message: types.Message) -> None:
    last = database.get_last_analysis(message.chat.id)
    if last:
        bot.send_message(
            message.chat.id,
            "💧 برای محاسبه نیاز آبی روزانه می‌توانید از اطلاعات آخرین آنالیزتان استفاده کنید یا وزن جدید وارد کنید:",
            reply_markup=keyboards.water_shortcut_keyboard(),
        )
    else:
        bot.send_message(
            message.chat.id,
            "⚖️ لطفاً وزن خود را به کیلوگرم وارد کنید (مثلاً 68.5):",
            reply_markup=keyboards.cancel_only(),
        )
        bot.register_next_step_handler(message, process_water_weight)


# ─── Profile flow: text steps (age → height → weight) ──────────────────────

def ask_height(message: types.Message) -> None:
    if is_cancel(message.text):
        cancel_flow(message.chat.id)
        return

    text = (message.text or "").strip()
    try:
        age = int(text)
        if not (5 <= age <= 120):
            raise ValueError
    except ValueError:
        bot.send_message(
            message.chat.id,
            "❌ سن وارد‌شده معتبر نیست.\nلطفاً یک عدد صحیح بین *۵* تا *۱۲۰* وارد کنید:",
            parse_mode="Markdown", reply_markup=keyboards.cancel_only(),
        )
        bot.register_next_step_handler(message, ask_height)
        return

    sessions[message.chat.id]["age"] = age
    bot.send_message(
        message.chat.id,
        f"✅ سن {age} سال ثبت شد.\n\n📏 لطفاً *قد* خود را به سانتی‌متر وارد کنید (مثلاً 175):",
        parse_mode="Markdown", reply_markup=keyboards.cancel_only(),
    )
    bot.register_next_step_handler(message, ask_weight)


def ask_weight(message: types.Message) -> None:
    if is_cancel(message.text):
        cancel_flow(message.chat.id)
        return

    text = (message.text or "").strip()
    try:
        height = float(text)
        if not (50 <= height <= 250):
            raise ValueError
    except ValueError:
        bot.send_message(
            message.chat.id,
            "❌ قد وارد‌شده معتبر نیست.\nلطفاً یک عدد بین *۵۰* تا *۲۵۰* سانتی‌متر وارد کنید:",
            parse_mode="Markdown", reply_markup=keyboards.cancel_only(),
        )
        bot.register_next_step_handler(message, ask_weight)
        return

    sessions[message.chat.id]["height"] = height
    bot.send_message(
        message.chat.id,
        f"✅ قد {height} سانتی‌متر ثبت شد.\n\n⚖️ لطفاً *وزن* خود را به کیلوگرم وارد کنید (مثلاً 68.5):",
        parse_mode="Markdown", reply_markup=keyboards.cancel_only(),
    )
    bot.register_next_step_handler(message, ask_activity)


def ask_activity(message: types.Message) -> None:
    if is_cancel(message.text):
        cancel_flow(message.chat.id)
        return

    text = (message.text or "").strip()
    try:
        weight = float(text)
        if not (15 <= weight <= 350):
            raise ValueError
    except ValueError:
        bot.send_message(
            message.chat.id,
            "❌ وزن وارد‌شده معتبر نیست.\nلطفاً یک عدد بین *۱۵* تا *۳۵۰* کیلوگرم وارد کنید:",
            parse_mode="Markdown", reply_markup=keyboards.cancel_only(),
        )
        bot.register_next_step_handler(message, ask_activity)
        return

    sessions[message.chat.id]["weight"] = weight
    bot.send_message(message.chat.id, "✅ وزن ثبت شد.", reply_markup=types.ReplyKeyboardRemove())
    bot.send_message(message.chat.id, "🏃 سطح فعالیت بدنی روزانه‌تان را انتخاب کنید:", reply_markup=keyboards.activity_keyboard())


# ─── Water calculator: standalone text step ─────────────────────────────────

def process_water_weight(message: types.Message) -> None:
    if is_cancel(message.text):
        cancel_flow(message.chat.id)
        return

    text = (message.text or "").strip()
    try:
        weight = float(text)
        if not (15 <= weight <= 350):
            raise ValueError
    except ValueError:
        bot.send_message(
            message.chat.id,
            "❌ وزن وارد‌شده معتبر نیست.\nلطفاً یک عدد بین *۱۵* تا *۳۵۰* کیلوگرم وارد کنید:",
            parse_mode="Markdown", reply_markup=keyboards.cancel_only(),
        )
        bot.register_next_step_handler(message, process_water_weight)
        return

    sessions[message.chat.id] = {"water_weight": weight}
    bot.send_message(message.chat.id, "✅ وزن ثبت شد.", reply_markup=types.ReplyKeyboardRemove())
    bot.send_message(
        message.chat.id,
        "برای دقت بیشتر، سطح فعالیت بدنی‌تان را انتخاب کنید:",
        reply_markup=keyboards.activity_keyboard(prefix="water:activity"),
    )


# ─── Callback query dispatcher ──────────────────────────────────────────────

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call: types.CallbackQuery) -> None:
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    data = call.data
    first_name = call.from_user.first_name or ""

    if data.startswith("profile:gender:"):
        gender = data.split(":")[2]
        sessions[chat_id] = {"gender": gender}
        bot.edit_message_text(
            f"✅ جنسیت: {GENDERS[gender]}\n\n👤 لطفاً *سن* خود را وارد کنید (عدد صحیح، مثلاً 25):",
            chat_id, call.message.message_id, parse_mode="Markdown",
        )
        bot.register_next_step_handler(call.message, ask_height)

    elif data.startswith("profile:activity:"):
        activity = data.split(":")[2]
        sessions.setdefault(chat_id, {})["activity"] = activity
        bot.edit_message_text(f"✅ سطح فعالیت: {ACTIVITY_LEVELS[activity]['label']}", chat_id, call.message.message_id)
        bot.send_message(chat_id, "🎯 هدف شما از این برنامه چیست؟", reply_markup=keyboards.goal_keyboard())

    elif data.startswith("profile:goal:"):
        goal = data.split(":")[2]
        sessions.setdefault(chat_id, {})["goal"] = goal
        bot.edit_message_text(f"✅ هدف: {GOALS[goal]['label']}", chat_id, call.message.message_id)
        bot.send_message(chat_id, "🍽 نوع رژیم غذایی مورد نظرتان را انتخاب کنید:", reply_markup=keyboards.diet_keyboard())

    elif data.startswith("profile:diet:"):
        diet = data.split(":")[2]
        sessions.setdefault(chat_id, {})["diet"] = diet
        bot.edit_message_text(f"✅ نوع رژیم: {DIET_TYPES[diet]}", chat_id, call.message.message_id)

        required = {"gender", "age", "height", "weight", "activity", "goal", "diet"}
        if not required.issubset(sessions.get(chat_id, {})):
            bot.send_message(chat_id, "⚠️ اطلاعات ناقص است، لطفاً دوباره شروع کنید.", reply_markup=keyboards.main_menu())
            sessions.pop(chat_id, None)
            return

        bot.send_message(chat_id, "⏳ در حال محاسبه...")
        result_text = build_result_text(chat_id, first_name)
        bot.send_message(chat_id, result_text, parse_mode="Markdown", reply_markup=keyboards.result_keyboard())

    elif data.startswith("water:activity:"):
        activity = data.split(":")[2]
        weight = sessions.get(chat_id, {}).get("water_weight")
        if weight is None:
            bot.send_message(chat_id, "⚠️ اطلاعات منقضی شده، دوباره از منوی «💧 نیاز آبی روزانه» شروع کنید.", reply_markup=keyboards.main_menu())
            return
        water = calculate_water_liters(weight, activity)
        bot.edit_message_text(f"✅ سطح فعالیت: {ACTIVITY_LEVELS[activity]['label']}", chat_id, call.message.message_id)
        bot.send_message(
            chat_id,
            f"💧 با وزن *{weight}* کیلوگرم، نیاز آبی روزانه پیشنهادی شما *{water} لیتر* است.\n\n"
            f"_این مقدار شامل آب موجود در غذا نیست و بهتر است در طول روز به‌تدریج مصرف شود._",
            parse_mode="Markdown", reply_markup=keyboards.main_menu(),
        )
        sessions.pop(chat_id, None)

    elif data == "water:use_last":
        last = database.get_last_analysis(chat_id)
        if not last:
            bot.send_message(chat_id, "⚖️ لطفاً وزن خود را به کیلوگرم وارد کنید:", reply_markup=keyboards.cancel_only())
            bot.register_next_step_handler(call.message, process_water_weight)
            return
        water = calculate_water_liters(last["weight"], last["activity"])
        bot.send_message(
            chat_id,
            f"💧 با وزن ثبت‌شده *{last['weight']}* کیلوگرم، نیاز آبی روزانه پیشنهادی شما *{water} لیتر* است.",
            parse_mode="Markdown", reply_markup=keyboards.main_menu(),
        )

    elif data == "water:new_weight":
        bot.send_message(chat_id, "⚖️ لطفاً وزن خود را به کیلوگرم وارد کنید:", reply_markup=keyboards.cancel_only())
        bot.register_next_step_handler(call.message, process_water_weight)

    elif data == "plan:next_day":
        session = sessions.get(chat_id)
        if session and "plan_key" in session:
            day = session["day"] % 3 + 1
            session["day"] = day
            plan_key, diet = session["plan_key"], session["diet"]
        else:
            last = database.get_last_analysis(chat_id)
            if not last:
                bot.send_message(chat_id, "برای دیدن برنامه غذایی، ابتدا یک آنالیز انجام دهید.", reply_markup=keyboards.main_menu())
                return
            plan_key, diet, day = last["bmi_category"], last["diet"], 2
            sessions[chat_id] = {"plan_key": plan_key, "diet": diet, "day": day}
        bot.send_message(chat_id, build_meal_section(plan_key, diet, day), parse_mode="Markdown", reply_markup=keyboards.result_keyboard())

    elif data == "menu:analyze":
        start_profile_flow(chat_id)

    elif data == "menu:history":
        show_history(chat_id)


# ─── Fallback for anything that doesn't match a known step ─────────────────

@bot.message_handler(func=lambda m: True)
def handle_unknown(message: types.Message) -> None:
    if is_cancel(message.text):
        cancel_flow(message.chat.id)
        return
    bot.send_message(
        message.chat.id,
        "🤔 متوجه پیام شما نشدم.\nلطفاً از دکمه‌های منو استفاده کنید 👇",
        reply_markup=keyboards.main_menu(),
    )


# ─── Entry point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("🥦 NutriBot is running...")
    bot.infinity_polling()
