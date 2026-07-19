# keyboards.py
# Every keyboard the bot shows, built in one place so bot.py stays readable.

from telebot import types
from calculations import ACTIVITY_LEVELS, GOALS, DIET_TYPES, GENDERS

BTN_ANALYZE = "📊 آنالیز بدنی و برنامه غذایی"
BTN_WATER = "💧 نیاز آبی روزانه"
BTN_HISTORY = "📋 سابقه من"
BTN_HELP = "❓ راهنما"
BTN_ABOUT = "ℹ️ درباره ربات"
BTN_CANCEL = "❌ انصراف"


def main_menu() -> types.ReplyKeyboardMarkup:
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(BTN_ANALYZE)
    kb.row(BTN_WATER, BTN_HISTORY)
    kb.row(BTN_HELP, BTN_ABOUT)
    return kb


def cancel_only() -> types.ReplyKeyboardMarkup:
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(BTN_CANCEL)
    return kb


def gender_keyboard() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton(GENDERS["male"], callback_data="profile:gender:male"),
        types.InlineKeyboardButton(GENDERS["female"], callback_data="profile:gender:female"),
    )
    return kb


def activity_keyboard(prefix: str = "profile:activity") -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    for key, info in ACTIVITY_LEVELS.items():
        kb.add(types.InlineKeyboardButton(info["label"], callback_data=f"{prefix}:{key}"))
    return kb


def goal_keyboard() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    for key, info in GOALS.items():
        kb.add(types.InlineKeyboardButton(info["label"], callback_data=f"profile:goal:{key}"))
    return kb


def diet_keyboard() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    for key, label in DIET_TYPES.items():
        kb.add(types.InlineKeyboardButton(label, callback_data=f"profile:diet:{key}"))
    return kb


def result_keyboard() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("🍽 روز بعد برنامه", callback_data="plan:next_day"),
    )
    kb.row(
        types.InlineKeyboardButton("🔄 آنالیز مجدد", callback_data="menu:analyze"),
        types.InlineKeyboardButton("📋 سابقه من", callback_data="menu:history"),
    )
    return kb


def water_shortcut_keyboard() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("⚡️ استفاده از اطلاعات آخرین آنالیز", callback_data="water:use_last"))
    kb.add(types.InlineKeyboardButton("✍️ وارد کردن وزن جدید", callback_data="water:new_weight"))
    return kb
