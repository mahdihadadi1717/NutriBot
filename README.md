# NutriBot 🥦

A Telegram nutrition-analysis bot. The user is guided through a short profile
(gender, age, height, weight, activity level, goal, diet type) and gets back
their BMI, daily calorie and water targets, a macronutrient breakdown, and a
rotating 3-day meal plan. The whole flow runs on inline/reply keyboards — the
user only has to type three numbers (age, height, weight).

## Features

- BMI calculation and body status classification
- BMR (Mifflin-St Jeor equation) and TDEE based on activity level
- Calorie target adjusted for the user's goal (lose / maintain / gain)
- Macronutrient estimates (protein, carbs, fat)
- Standalone daily water intake calculator (from scratch or from the last analysis)
- 3-day meal plan for each BMI category, in both a regular and a vegetarian version
- Analysis history stored in SQLite and shown on request (last 5 entries)
- Fully button-driven UI (reply keyboard menu + inline keyboards)

## Setup

```bash
git clone <your-repository-url>
cd <repo-folder>
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Get a bot token from [@BotFather](https://t.me/BotFather) and put it in `.env`:

```
BOT_TOKEN=1234567890:AA...your-real-token
```

Then run it:

```bash
python3 bot.py
```

## Project structure

| File | Responsibility |
|---|---|
| `bot.py` | Handlers and conversation logic |
| `calculations.py` | BMI, BMR, TDEE, water and macro formulas |
| `data.py` | The 3-day meal plans |
| `keyboards.py` | Inline/reply keyboard builders |
| `database.py` | SQLite storage for analysis history |

## Note

The bot's output is for general/educational purposes only and does not
replace advice from a doctor or a registered dietitian.
