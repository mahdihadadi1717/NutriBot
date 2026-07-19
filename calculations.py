# calculations.py
# All numeric logic used by the bot lives here, kept separate from the
# Telegram-specific code so it can be tested or reused on its own.

ACTIVITY_LEVELS = {
    "sedentary":   {"label": "🛋 کم‌تحرک (بدون ورزش یا خیلی کم)", "factor": 1.20, "water_bonus": 0},
    "light":       {"label": "🚶 فعالیت سبک (۱ تا ۳ روز در هفته)", "factor": 1.375, "water_bonus": 150},
    "moderate":    {"label": "🏃 فعالیت متوسط (۳ تا ۵ روز در هفته)", "factor": 1.55, "water_bonus": 350},
    "active":      {"label": "🏋️ فعالیت زیاد (۶ تا ۷ روز در هفته)", "factor": 1.725, "water_bonus": 500},
    "very_active": {"label": "🔥 فعالیت خیلی زیاد (ورزشکار / کار بدنی)", "factor": 1.90, "water_bonus": 700},
}

GOALS = {
    "lose":     {"label": "📉 کاهش وزن", "delta": -450},
    "maintain": {"label": "⚖️ حفظ وزن فعلی", "delta": 0},
    "gain":     {"label": "📈 افزایش وزن و عضله‌سازی", "delta": 400},
}

DIET_TYPES = {
    "normal":     "🍗 معمولی (شامل گوشت و مرغ)",
    "vegetarian": "🥦 گیاهی",
}

GENDERS = {
    "male":   "👨 مرد",
    "female": "👩 زن",
}


def calculate_bmi(weight_kg: float, height_cm: float) -> float:
    height_m = height_cm / 100
    return round(weight_kg / (height_m ** 2), 2)


def classify_bmi(bmi: float):
    """Returns (status_label, emoji, meal_plan_key)."""
    if bmi < 18.5:
        return "کمبود وزن", "⚠️", "underweight"
    elif bmi < 25:
        return "نرمال", "✅", "normal"
    elif bmi < 30:
        return "اضافه‌وزن", "🟡", "overweight"
    else:
        return "چاق", "🔴", "obese"


def calculate_bmr(gender: str, weight_kg: float, height_cm: float, age: int) -> float:
    """Mifflin-St Jeor equation."""
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return base + 5 if gender == "male" else base - 161


def calculate_tdee(bmr: float, activity_key: str) -> float:
    factor = ACTIVITY_LEVELS[activity_key]["factor"]
    return bmr * factor


def apply_goal(tdee: float, goal_key: str) -> float:
    return max(tdee + GOALS[goal_key]["delta"], 1000)


def calculate_water_liters(weight_kg: float, activity_key: str) -> float:
    base_ml = weight_kg * 33
    bonus_ml = ACTIVITY_LEVELS[activity_key]["water_bonus"]
    return round((base_ml + bonus_ml) / 1000, 1)


def calculate_macros(calories: float, weight_kg: float, goal_key: str) -> dict:
    protein_per_kg = {"lose": 2.0, "maintain": 1.6, "gain": 2.2}[goal_key]
    protein_g = weight_kg * protein_per_kg
    protein_kcal = protein_g * 4

    fat_kcal = calories * 0.28
    fat_g = fat_kcal / 9

    carb_kcal = max(calories - protein_kcal - fat_kcal, 0)
    carb_g = carb_kcal / 4

    return {
        "protein": round(protein_g),
        "fat": round(fat_g),
        "carbs": round(carb_g),
    }


def calculate_ideal_weight_range(height_cm: float) -> tuple:
    height_m = height_cm / 100
    low = round(18.5 * height_m ** 2, 1)
    high = round(24.9 * height_m ** 2, 1)
    return low, high
