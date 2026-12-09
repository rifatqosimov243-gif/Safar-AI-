import os
import threading
from flask import Flask
import telebot
from telebot import types
from google import genai
from google.genai import types as genai_types

BOT_TOKEN = os.environ.get("BOT_TOKEN", "BU_YERGA_BOT_TOKEN_YOZING")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "BU_YERGA_GEMINI_API_KALIT_YOZING")

bot = telebot.TeleBot(BOT_TOKEN)
client = genai.Client(api_key=GEMINI_API_KEY)

user_states = {}

app = Flask(__name__)

@app.route('/')
def home():
    return "SafarAI Bot 24/7 ishlamoqda!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

UI_TEXTS = {
    "uz": {
        "welcome": "Assalomu alaykum, **{name}**! 👋\n\nMen **SafarAI** — sizning aqlli sayohat gidingizman.\nQaysi shaharga sayohat qilmoqchisiz?",
        "ask_days": "📍 Shahar: **{city}**\n\nSayohat necha kun davom etadi?",
        "days": ["1 kun", "2 kun", "3 kun", "5 kun"],
        "ask_budget": "📍 Shahar: **{city}**\n⏳ Muddat: **{days}**\n\nTaxminiy byudjetingiz qancha? Tugmani bosing yoki o‘z summangizni yozib yuboring:",
        "budgets": [
            ("💵 500 ming so'm", "500 000 so'm (tejamkor)"),
            ("💵 1.5 mln so'm", "1 500 000 so'm (o'rtacha)"),
            ("💵 3 mln so'm", "3 000 000 so'm (qulay)"),
            ("💎 VIP", "Cheklanmagan VIP")
        ],
        "ask_comp": "📍 Shahar: **{city}**\n⏳ Muddat: **{days}**\n💰 Byudjet: **{budget}**\n\nKim bilan bormoqchisiz?",
        "comps": [
            ("🧍 Yolg'iz", "Yolg'iz"),
            ("👨‍👩‍👧‍👦 Oila bilan", "Oila bilan"),
            ("👯‍♂️ Do'stlar bilan", "Do'stlar bilan"),
            ("💑 Juftlik", "Juftlik")
        ],
        "loading": "⏳ **AI Gid marshrut va xarajatlarni hisoblamoqda...**\n*(5-10 soniya kutib turing)*",
        "restart": "🔄 Yangi sayohat rejalashtirish",
        "error": "❌ Xatolik yuz berdi: {err}\nQaytadan /start bosing.",
        "lang_name": "O'zbekcha"
    },
    "en": {
        "welcome": "Hello, **{name}**! 👋\n\nI am **SafarAI** — your smart travel guide for Uzbekistan.\nWhich city do you want to visit?",
        "ask_days": "📍 City: **{city}**\n\nHow many days will your trip last?",
        "days": ["1 day", "2 days", "3 days", "5 days"],
        "ask_budget": "📍 City: **{city}**\n⏳ Duration: **{days}**\n\nWhat is your approximate budget? Pick an option or type your own amount:",
        "budgets": [
            ("💵 $50 (Budget)", "$50 (Budget)"),
            ("💵 $150 (Standard)", "$150 (Standard)"),
            ("💵 $300 (Comfort)", "$300 (Comfort)"),
            ("💎 VIP", "Unlimited VIP")
        ],
        "ask_comp": "📍 City: **{city}**\n⏳ Duration: **{days}**\n💰 Budget: **{budget}**\n\nWho are you traveling with?",
        "comps": [
            ("🧍 Solo", "Solo traveler"),
            ("👨‍👩‍👧‍👦 Family", "Family"),
            ("👯‍♂️ Friends", "Friends"),
            ("💑 Couple", "Couple")
        ],
        "loading": "⏳ **AI Guide is building your itinerary and budget...**\n*(Please wait 5-10 seconds)*",
        "restart": "🔄 Plan another trip",
        "error": "❌ An error occurred: {err}\nPress /start to try again.",
        "lang_name": "English"
    },
    "ru": {
        "welcome": "Здравствуйте, **{name}**! 👋\n\nЯ **SafarAI** — ваш умный туристический гид по Узбекистану.\nКакой город хотите посетить?",
        "ask_days": "📍 Город: **{city}**\n\nСколько дней продлится поездка?",
        "days": ["1 день", "2 дня", "3 дня", "5 дней"],
        "ask_budget": "📍 Город: **{city}**\n⏳ Длительность: **{days}**\n\nКакой примерный бюджет? Выберите вариант или напишите свою сумму:",
        "budgets": [
            ("💵 $50 (Эконом)", "$50 (Эконом)"),
            ("💵 $150 (Средний)", "$150 (Средний)"),
            ("💵 $300 (Комфорт)", "$300 (Комфорт)"),
            ("💎 VIP", "Безлимитный VIP")
        ],
        "ask_comp": "📍 Город: **{city}**\n⏳ Длительность: **{days}**\n💰 Бюджет: **{budget}**\n\nС кем вы едете?",
        "comps": [
            ("🧍 Один / Одна", "Один / Одна"),
            ("👨‍👩‍👧‍👦 С семьёй", "С семьёй"),
            ("👯‍♂️ С друзьями", "С друзьями"),
            ("💑 Пара", "Пара")
        ],
        "loading": "⏳ **AI-гид составляет маршрут и расчёт расходов...**\n*(Подождите 5-10 секунд)*",
        "restart": "🔄 Спланировать новую поездку",
        "error": "❌ Произошла ошибка: {err}\nНажмите /start и попробуйте снова.",
        "lang_name": "Русский"
    }
}

def safe_send_message(chat_id, text, reply_markup=None):
    try:
        bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        clean_text = text.replace("**", "").replace("*", "").replace("`", "")
        bot.send_message(chat_id, clean_text, reply_markup=reply_markup)

def get_user(chat_id, first_name="Guest"):
    if chat_id not in user_states:
        user_states[chat_id] = {
            "step": None,
            "data": {"name": first_name, "lang": "uz"}
        }
    return user_states[chat_id]

def build_system_instruction(lang):
    lang_label = UI_TEXTS[lang]["lang_name"]
    return f"""
You are SafarAI, an experienced local travel guide and trip planner for Uzbekistan.
CRITICAL RULE: Write your ENTIRE response strictly in {lang_label} ({lang}).

Structure your response clearly with emojis:
1. Budget analysis (whether the budget fits and how to optimize it).
2. Day-by-day itinerary (Morning, Afternoon, Evening with real landmarks in Uzbekistan).
3. Estimated expenses (transport, entrance tickets, food — mention both local UZS and approximate USD if helpful).
4. Local guide tips (where to try authentic national dishes, taxi & safety tips for tourists).

Keep it concise, clear, and easy to read on Telegram (max 3000 characters). Avoid unmatched markdown asterisks or underscores.
"""

def send_companion_menu(chat_id, lang, message_id=None, is_new_message=False):
    state = get_user(chat_id)
    info = state["data"]
    t = UI_TEXTS[lang]

    markup = types.InlineKeyboardMarkup(row_width=2)
    for label, val in t["comps"]:
        markup.add(types.InlineKeyboardButton(label, callback_data=f"comp_{val}"))

    text = t["ask_comp"].format(
        city=info.get("city", ""),
        days=info.get("days", ""),
        budget=info.get("budget", "")
    )

    if is_new_message or message_id is None:
        safe_send_message(chat_id, text, reply_markup=markup)
    else:
        try:
            bot.edit_message_text(text, chat_id, message_id, parse_mode="Markdown", reply_markup=markup)
        except Exception:
            bot.edit_message_text(text.replace("**", ""), chat_id, message_id, reply_markup=markup)

def generate_and_send_plan(chat_id, comp, status_message_id=None):
    state = get_user(chat_id)
    info = state["data"]
    lang = info.get("lang", "uz")
    t = UI_TEXTS[lang]

    if status_message_id:
        try:
            bot.edit_message_text(t["loading"], chat_id, status_message_id, parse_mode="Markdown")
        except Exception:
            pass
    else:
        safe_send_message(chat_id, t["loading"])

    prompt = (
        f"Language: {t['lang_name']}\n"
        f"City in Uzbekistan: {info.get('city')}\n"
        f"Duration: {info.get('days')}\n"
        f"Budget: {info.get('budget')}\n"
        f"Travelers: {comp}\n"
        "Create a practical travel plan."
    )

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                system_instruction=build_system_instruction(lang)
            )
        )

        restart_markup = types.InlineKeyboardMarkup()
        restart_markup.add(types.InlineKeyboardButton(t["restart"], callback_data="restart"))

        safe_send_message(chat_id, response.text, reply_markup=restart_markup)

    except Exception as e:
        safe_send_message(chat_id, t["error"].format(err=str(e)))

@bot.message_handler(commands=['start'])
def send_welcome(message):
    chat_id = message.chat.id
    user_states[chat_id] = {
        "step": None,
        "data": {"name": message.from_user.first_name, "lang": "uz"}
    }

    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("🇺🇿 O‘zbekcha", callback_data="lang_uz"),
        types.InlineKeyboardButton("🇬🇧 English", callback_data="lang_en"),
        types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")
    )

    safe_send_message(
        chat_id,
        f"Assalomu alaykum, **{message.from_user.first_name}**! / Hello! / Здравствуйте!\n\n"
        "Tilni tanlang / Choose language / Выберите язык:",
        reply_markup=markup
    )

def show_cities(chat_id, message_id, lang):
    state = get_user(chat_id)
    t = UI_TEXTS[lang]
    markup = types.InlineKeyboardMarkup(row_width=2)
    cities = [
        types.InlineKeyboardButton("🕌 Samarqand", callback_data="city_Samarkand"),
        types.InlineKeyboardButton("🏰 Buxoro", callback_data="city_Bukhara"),
        types.InlineKeyboardButton("🏜 Xiva", callback_data="city_Khiva"),
        types.InlineKeyboardButton("🏙 Toshkent", callback_data="city_Tashkent"),
        types.InlineKeyboardButton("⛰ Zomin", callback_data="city_Zaamin"),
        types.InlineKeyboardButton("🏛 Shahrisabz", callback_data="city_Shakhrisabz")
    ]
    markup.add(*cities)
    text = t["welcome"].format(name=state["data"].get("name", "Guest"))
    try:
        bot.edit_message_text(text, chat_id, message_id, parse_mode="Markdown", reply_markup=markup)
    except Exception:
        bot.edit_message_text(text.replace("**", ""), chat_id, message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    chat_id = call.message.chat.id
    data = call.data
    state = get_user(chat_id, call.from_user.first_name)

    if data.startswith("lang_"):
        lang = data.split("_")[1]
        state["data"]["lang"] = lang
        state["step"] = None
        show_cities(chat_id, call.message.message_id, lang)

    elif data.startswith("city_"):
        city = data.split("_")[1]
        state["data"]["city"] = city
        state["step"] = None
        lang = state["data"].get("lang", "uz")
        t = UI_TEXTS[lang]

        markup = types.InlineKeyboardMarkup(row_width=2)
        for d in t["days"]:
            markup.add(types.InlineKeyboardButton(d, callback_data=f"days_{d}"))

        text = t["ask_days"].format(city=city)
        try:
            bot.edit_message_text(text, chat_id, call.message.message_id, parse_mode="Markdown", reply_markup=markup)
        except Exception:
            bot.edit_message_text(text.replace("**", ""), chat_id, call.message.message_id, reply_markup=markup)

    elif data.startswith("days_"):
        days = data.split("_")[1]
        state["data"]["days"] = days
        state["step"] = "waiting_budget"
        lang = state["data"].get("lang", "uz")
        t = UI_TEXTS[lang]

        markup = types.InlineKeyboardMarkup(row_width=2)
        for label, val in t["budgets"]:
            markup.add(types.InlineKeyboardButton(label, callback_data=f"budget_{val}"))

        text = t["ask_budget"].format(city=state["data"]["city"], days=days)
        try:
            bot.edit_message_text(text, chat_id, call.message.message_id, parse_mode="Markdown", reply_markup=markup)
        except Exception:
            bot.edit_message_text(text.replace("**", ""), chat_id, call.message.message_id, reply_markup=markup)

    elif data.startswith("budget_"):
        budget = data.split("_", 1)[1]
        state["data"]["budget"] = budget
        state["step"] = None
        lang = state["data"].get("lang", "uz")
        send_companion_menu(chat_id, lang, message_id=call.message.message_id, is_new_message=False)

    elif data.startswith("comp_"):
        comp = data.split("_", 1)[1]
        state["step"] = None
        generate_and_send_plan(chat_id, comp, status_message_id=call.message.message_id)

    elif data == "restart":
        send_welcome(call.message)

@bot.message_handler(func=lambda message: True)
def handle_custom_text(message):
    chat_id = message.chat.id
    state = get_user(chat_id, message.from_user.first_name)

    if state.get("step") == "waiting_budget":
        custom_budget = message.text.strip()
        state["data"]["budget"] = custom_budget
        state["step"] = None
        lang = state["data"].get("lang", "uz")
        send_companion_menu(chat_id, lang, is_new_message=True)

if __name__ == "__main__":
    threading.Thread(target=run_web).start()
    print("Bot ishga tushdi...")
    bot.infinity_polling()
                         
