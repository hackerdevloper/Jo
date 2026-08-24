import os
import subprocess
import logging
import telebot
from flask import Flask, request
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# Aapka Token aur Admin ID
TOKEN = '8689630024:AAFV3TXy1rEJ7IDh23U8QTmV3sKIBhXzktU'
ADMIN_ID = 1520382196

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Uploaded bots ko save karne ke liye folder
UPLOAD_DIR = 'hosted_bots'
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Active running processes ko track karne ke liye dictionary
running_processes = {}

@bot.message_handler(commands=['start'])
def send_welcome(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "⚠️ Yeh ek private hosting bot hai!")
        return
        
    help_text = (
        "🚀 *Welcome to Python Bot Hosting Panel!*\n\n"
        "Aap is bot par apni koi bhi `.py` file bhej sakte hain aur use host/run kar sakte hain.\n\n"
        "📌 *Commands:*\n"
        "• `.py` file direct upload karein (Caption me kuch mat likhiye)\n"
        "/list - Dekhein kaun-kaun si files uploaded hain\n"
        "/run <filename.py> - Kisi bot ko start karein\n"
        "/stop <filename.py> - Chal rahe bot ko band karein\n"
        "/status - Active bots ki list dekhein"
    )
    bot.reply_to(message, help_text, parse_mode="Markdown")

# Python files (.py) ko receive karke save karna
@bot.message_handler(content_types=['document'])
def handle_docs(message):
    if message.from_user.id != ADMIN_ID:
        return
        
    file_info = message.document
    file_name = file_info.file_name
    
    if not file_name.endswith('.py'):
        bot.reply_to(message, "❌ Sirf Python (`.py`) files hi accept ki jaati hain!")
        return
        
    try:
        file_path = os.path.join(UPLOAD_DIR, file_name)
        file_info_obj = bot.get_file(file_info.file_id)
        downloaded_file = bot.download_file(file_info_obj.file_path)
        
        with open(file_path, 'wb') as f:
            f.write(downloaded_file)
            
        bot.reply_to(message, f"✅ File successfully saved!\n📁 Name: `{file_name}`\n\nAb ise run karne ke liye likhein:\n`/run {file_name}`", parse_mode="Markdown")
    except Exception as e:
        bot.reply_to(message, f"❌ Error saving file: {e}")

# Uploaded files ki list dekhna (/list)
@bot.message_handler(commands=['list'])
def list_files(message):
    if message.from_user.id != ADMIN_ID:
        return
        
    files = os.listdir(UPLOAD_DIR)
    if not files:
        bot.reply_to(message, "📂 Koi bhi Python file uploaded nahi hai.")
        return
        
    file_list_str = "\n".join([f"• `{f}`" for f in files])
    bot.reply_to(message, f"📂 **Hosted Bots Directory:**\n\n{file_list_str}", parse_mode="Markdown")

# Kisi bot ko background me run karna (/run filename.py)
@bot.message_handler(commands=['run'])
def run_bot_file(message):
    if message.from_user.id != ADMIN_ID:
        return
        
    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, "⚠️ Sahi tarika: `/run filename.py`", parse_mode="Markdown")
        return
        
    filename = args[1]
    file_path = os.path.join(UPLOAD_DIR, filename)
    
    if not os.path.exists(file_path):
        bot.reply_to(message, f"❌ `{filename}` naam ki koi file nahi mili. `/list` check karein.", parse_mode="Markdown")
        return
        
    if filename in running_processes and running_processes[filename].poll() is None:
        bot.reply_to(message, f"⚠️ `{filename}` pehle se hi background me chal raha hai!")
        return
        
    try:
        # Background process me python file run karna
        process = subprocess.Popen(['python', file_path])
        running_processes[filename] = process
        bot.reply_to(message, f"🚀 `{filename}` successfully background me run ho gaya hai! (PID: {process.pid})", parse_mode="Markdown")
    except Exception as e:
        bot.reply_to(message, f"❌ Bot run karne me error aayi: {e}")

# Chal rahe bot ko stop karna (/stop filename.py)
@bot.message_handler(commands=['stop'])
def stop_bot_file(message):
    if message.from_user.id != ADMIN_ID:
        return
        
    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, "⚠️ Sahi tarika: `/stop filename.py`", parse_mode="Markdown")
        return
        
    filename = args[1]
    if filename in running_processes and running_processes[filename].poll() is None:
        running_processes[filename].terminate()
        del running_processes[filename]
        bot.reply_to(message, f"🛑 `{filename}` ko stop kar diya gaya hai.", parse_mode="Markdown")
    else:
        bot.reply_to(message, f"⚠️ `{filename}` active state me nahi mila.")

# Active status check karna (/status)
@bot.message_handler(commands=['status'])
def check_active_status(message):
    if message.from_user.id != ADMIN_ID:
        return
        
    active = [f for f, p in running_processes.items() if p.poll() is None]
    if not active:
        bot.reply_to(message, "🟢 Hosting Manager active hai, par koi doosra bot abhi running nahi hai.")
    else:
        active_str = "\n".join([f"• `{f}`" for f in active])
        bot.reply_to(message, f"⚡ **Currently Running Bots:**\n\n{active_str}", parse_mode="Markdown")

# Webhook / Polling Switcher for Termux & Render
@app.route(f'/{TOKEN}', methods=['POST'])
def receive_message():
    if request.headers.get('content-type') == 'application/json':
        json_string = request.get_data().decode('utf-8')
        update = telebot.types.Update.de_json(json_string)
        bot.process_new_updates([update])
        return "OK", 200
    else:
        return "Invalid request", 403

@app.route('/')
def index():
    return "Python Hosting Manager is active!"

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    RENDER_EXTERNAL_URL = os.getenv('RENDER_EXTERNAL_URL')
    
    if RENDER_EXTERNAL_URL:
        bot.remove_webhook()
        bot.set_webhook(url=f"{RENDER_EXTERNAL_URL}/{TOKEN}")
        logger.info(f"Webhook set to: {RENDER_EXTERNAL_URL}/{TOKEN}")
        app.run(host="0.0.0.0", port=port)
    else:
        logger.info("Running Hosting Manager locally on Termux via Polling...")
        bot.remove_webhook()
        bot.infinity_polling()
        