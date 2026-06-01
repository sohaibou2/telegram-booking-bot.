import os
import telebot
from telebot import types
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading

# التوكن الخاص بك
TOKEN = '8372318766:AAGyedBJsbApJbqxXu4DxhauriBP3gMS6uI'
bot = telebot.TeleBot(TOKEN)

# إعداد قاعدة البيانات
conn = sqlite3.connect('appointments.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('''CREATE TABLE IF NOT EXISTS bookings 
                  (id INTEGER PRIMARY KEY, name TEXT, phone TEXT, date TEXT, time TEXT)''')
conn.commit()

user_data = {}

@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = types.InlineKeyboardMarkup()
    btn = types.InlineKeyboardButton("📅 حجز موعد استشارة/تدريب", callback_data='book')
    markup.add(btn)
    bot.send_message(message.chat.id, 
                     "أهلاً بك! هذا نظام مخصص لجدولة وحجز المواعيد.\nاضغط على الزر بالأسفل للبدء:", 
                     reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == 'book')
def choose_date(call):
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    markup.add('الأحد', 'الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس')
    msg = bot.send_message(call.message.chat.id, "الرجاء اختيار اليوم المناسب لك:", reply_markup=markup)
    bot.register_next_step_handler(msg, process_date_step)

def process_date_step(message):
    user_data[message.chat.id] = {'date': message.text}
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    markup.add('10:00 صباحاً', '02:00 مساءً', '05:00 مساءً')
    msg = bot.send_message(message.chat.id, "ممتاز، الآن اختر التوقيت المناسب:", reply_markup=markup)
    bot.register_next_step_handler(msg, process_time_step)

def process_time_step(message):
    user_data[message.chat.id]['time'] = message.text
    msg = bot.send_message(message.chat.id, "الرجاء إدخال اسمك الكريم:", reply_markup=types.ReplyKeyboardRemove())
    bot.register_next_step_handler(msg, process_name_step)

def process_name_step(message):
    user_data[message.chat.id]['name'] = message.text
    msg = bot.send_message(message.chat.id, "أخيراً، يرجى إدخال رقم هاتفك للتواصل:")
    bot.register_next_step_handler(msg, process_phone_step)

def process_phone_step(message):
    chat_id = message.chat.id
    name = user_data[chat_id]['name']
    phone = message.text
    date = user_data[chat_id]['date']
    time = user_data[chat_id]['time']
    
    cursor.execute("INSERT INTO bookings (name, phone, date, time) VALUES (?, ?, ?, ?)", 
                   (name, phone, date, time))
    conn.commit()
    
    txt = f"✅ تم تأكيد حجزك بنجاح!\n\n👤 الاسم: {name}\n📞 الهاتف: {phone}\n📅 اليوم: {date}\n⏰ الوقت: {time}\n\nسنتواصل معك قريباً."
    bot.send_message(chat_id, txt)

# خادم ويب وهمي لتخطي نظام Render المجاني
class WebServer(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(b"Bot is running...")

def run_web_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(('0.0.0.0', port), WebServer)
    server.serve_forever()

if __name__ == '__main__':
    # تشغيل خادم الويب في خلفية الكود
    threading.Thread(target=run_web_server, daemon=True).start()
    print("البوت ينطلق الآن بنجاح...")
    bot.infinity_polling()
