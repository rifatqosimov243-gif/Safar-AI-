import os
import threading
from flask import Flask
import telebot
from telebot import types
from google import genai
from google.genai import types as genai_types

# 1. API kalit va Tokenlarni olish (Render Environment Variables dan yoki to'g'ridan-to'g'ri)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "BU_YERGA_BOT_TOKEN_YOZING")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "BU_YERGA_GEMINI_API_KALIT_YOZING")

bot = telebot.TeleBot(BOT_TOKEN)
client = genai.Client(api_key=GEMINI_API_KEY)

# Foydalanuvchi tanlovlarini vaqtincha saqlash uchun lug'at
user_data = {}

# Render uchun kichik veb-server (bot o'chib qolmasligi uchun)
app = Flask(__name__)

@app.route('/')
def home():
    return "SafarAI Bot 24/7 ishlamoqda!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

# AI uchun mukammal Gid ko'rsatmasi (System Prompt)
SYSTEM_INSTRUCTION = """
Sen O'zbekiston bo'ylab eng tajribali mahalliy turistik gid va sayohat rejalashtiruvchisisisan (isming: SafarAI).
Vazifang: Foydalanuvchi bergan shahar, kunlar soni, byudjet va hamrohlar tarkibiga qarab, eng ideal, aniq va amaliy sayohat rejasini tuzib berish.

Javobingni har doim quyidagi tuzilmada, o'zbek tilida, chiroyli emojilar bilan yoz:
1. 📊 **Byudjet tahlili:** Berilgan pul bu sayohatga qanday yetishi haqida qisqa xulosa.
2. 🗓 **Soatbay marshrut:** Har bir kun uchun (Ertalab, Tushlik, Kechqurun) aniq manzillar va qilinadigan ishlar.
3. 💰 **Taxminiy xarajatlar:** Transport, kirish chiptalari va ovqatlanish uchun so'mdagi hisob-kitob.
4. 💡 **Mahalliy Gid sirlari (Layfxak):** Qayerda eng mazali milliy taom yeyish mumkin, nimadan ehtiyot bo'lish kerak.

Muhim qoida: Juda uzun bo'lib ketmasin, Telegramda o'qishga qulay, lo'nda va aniq bo'lsin (maksimal 3500 belgi).
"""

# /start komandasi
@bot.message_handler(commands=['start'])
def send_welcome(message):
    chat_id = message.chat.id
    user_data[chat_id] = {}
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    cities = [
        types.InlineKeyboardButton("🕌 Samarqand", callback_data="city_Samarqand"),
        types.InlineKeyboardButton("🏰 Buxoro", callback_data="city_Buxoro"),
        types.InlineKeyboardButton("🏜 Xiva", callback_data="city_Xiva"),
        types.InlineKeyboardButton("🏙 Toshkent", callback_data="city_Toshkent"),
        types.InlineKeyboardButton("⛰ Zomin", callback_data="city_Zomin"),
        types.InlineKeyboardButton("🏛 Shahrisabz", callback_data="city_Shahrisabz")
    ]
    markup.add(*cities)
    
    welcome_text = (
        f"Assalomu alaykum, **{message.from_user.first_name}**! 👋\n\n"
        "Men **SafarAI** — sizning shaxsiy aqlli sayohat gidingizman.\n"
        "O‘zbekistonning qaysi shahriga sayohat qilishni rejalashtiryapsiz? Tanlang:"
    )
    bot.send_message(chat_id, welcome_text, parse_mode="Markdown", reply_markup=markup)

# Tugmalar bosilganda ishlaydigan qism
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    chat_id = call.message.chat.id
    data = call.data

    if chat_id not in user_data:
        user_data[chat_id] = {}

    # 1. Shahar tanlanganda -> Kunlarni so'rash
    if data.startswith("city_"):
        city = data.split("_")[1]
        user_data[chat_id]['city'] = city
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        days = [
            types.InlineKeyboardButton("1 kun", callback_data="days_1 kun"),
            types.InlineKeyboardButton("2 kun", callback_data="days_2 kun"),
            types.InlineKeyboardButton("3 kun", callback_data="days_3 kun"),
            types.InlineKeyboardButton("5 kun", callback_data="days_5 kun")
        ]
        markup.add(*days)
        
        bot.edit_message_text(
            f"📍 Shahar: **{city}**\n\nSayohat necha kun davom etadi?",
            chat_id, call.message.message_id, parse_mode="Markdown", reply_markup=markup
        )

    # 2. Kun tanlanganda -> Byudjetni so'rash
    elif data.startswith("days_"):
        days = data.split("_")[1]
        user_data[chat_id]['days'] = days
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        budgets = [
            types.InlineKeyboardButton("💵 500 ming so'm", callback_data="budget_500 000 so'm (tejamkor)"),
            types.InlineKeyboardButton("💵 1.5 mln so'm", callback_data="budget_1 500 000 so'm (o'rtacha)"),
            types.InlineKeyboardButton("💵 3 mln so'm", callback_data="budget_3 000 000 so'm (qulay)"),
            types.InlineKeyboardButton("💎 Cheklanmagan (VIP)", callback_data="budget_Cheklanmagan VIP")
        ]
        markup.add(*budgets)
        
        bot.edit_message_text(
            f"📍 Shahar: **{user_data[chat_id]['city']}**\n"
            f"⏳ Muddat: **{days}**\n\n"
            "Taxminiy byudjetingiz qancha (yo'l kira va ovqatlanish uchun)?",
            chat_id, call.message.message_id, parse_mode="Markdown", reply_markup=markup
        )

    # 3. Byudjet tanlanganda -> Kim bilan borishini so'rash
    elif data.startswith("budget_"):
        budget = data.split("_")[1]
        user_data[chat_id]['budget'] = budget
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        companions = [
            types.InlineKeyboardButton("🧍 Yolg'iz", callback_data="comp_Yolg'iz"),
            types.InlineKeyboardButton("👨‍👩‍👧‍👦 Oila bilan", callback_data="comp_Oila bilan"),
            types.InlineKeyboardButton("👯‍♂️ Do'stlar bilan", callback_data="comp_Do'stlar bilan"),
            types.InlineKeyboardButton("💑 Juftlik", callback_data="comp_Juftlik")
        ]
        markup.add(*companions)
        
        bot.edit_message_text(
            f"📍 Shahar: **{user_data[chat_id]['city']}**\n"
            f"⏳ Muddat: **{user_data[chat_id]['days']}**\n"
            f"💰 Byudjet: **{budget}**\n\n"
            "Sayohatga kim bilan bormoqchisiz?",
            chat_id, call.message.message_id, parse_mode="Markdown", reply_markup=markup
        )

    # 4. Hamrohlar tanlanganda -> AI dan reja olish
    elif data.startswith("comp_"):
        comp = data.split("_")[1]
        info = user_data[chat_id]
        
        bot.edit_message_text(
            "⏳ **AI Gid siz uchun maxsus marshrut va xarajatlarni hisoblamoqda...**\n"
            "*(Bunga 5-10 soniya vaqt ketadi)*",
            chat_id, call.message.message_id, parse_mode="Markdown"
        )
        
        prompt = (
            f"Shahar: {info.get('city')}\n"
            f"Davomiyligi: {info.get('days')}\n"
            f"Byudjet: {info.get('budget')}\n"
            f"Kim bilan: {comp}\n"
            "Iltimos, shu ma'lumotlar asosida mukammal sayohat rejasini tuzib ber."
        )
        
        try:
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=genai_types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    temperature=0.7
                )
            )
            
            # Qayta boshlash tugmasi
            restart_markup = types.InlineKeyboardMarkup()
            restart_markup.add(types.InlineKeyboardButton("🔄 Yangi sayohat rejalashtirish", callback_data="restart"))
            
            bot.send_message(chat_id, response.text, parse_mode="Markdown", reply_markup=restart_markup)
            
        except Exception as e:
            bot.send_message(chat_id, f"❌ Xatolik yuz berdi: {str(e)}\nQaytadan /start bosing.")

    elif data == "restart":
        send_welcome(call.message)

# Botni va veb-serverni parallel ishga tushirish
if __name__ == "__main__":
    threading.Thread(target=run_web).start()
    print("Bot ishga tushdi...")
    bot.infinity_polling()
  
