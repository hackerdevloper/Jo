import os
import logging
import subprocess
import telebot
from flask import Flask, request

TOKEN = '8689630024:AAFV3TXy1rEJ7IDh23U8QTmV3sKIBhXzktU'
ADMIN_ID = 1520382196

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

UPLOAD_DIR = 'hosted_bots'
os.makedirs(UPLOAD_DIR, exist_ok=True)
running_processes = {}

@bot.message_handler(commands=['start'])
def send_welcome(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "⚠️ Yeh ek private hosting bot hai!")
        return
    bot.reply_to(message, "🚀 Python Bot Hosting Panel is Live on Render!")

@bot.message_handler(content_types=['document'])
def handle_docs(message):
    if message.from_user.id != ADMIN_ID:
        return
    file_info = message.document
    file_name = file_info.file_name
    if not file_name.endswith('.py'):
        bot.reply_to(message, "❌ Sirf .py files accept hongi!")
        return
    try:
        file_path = os.path.join(UPLOAD_DIR, file_name)
        file_info_obj = bot.get_file(file_info.file_id)
        downloaded_file = bot.download_file(file_info_obj.file_path)
        with open(file_path, 'wb') as f:
            f.write(downloaded_file)
        bot.reply_to(message, f"✅ Saved: `{file_name}`\nRun karne ke liye likhein: `/run {file_name}`", parse_mode="Markdown")
    except Exception as e:
        bot.reply_to(message, f"❌ Error: {e}")

@bot.message_handler(commands=['run'])
def run_bot_file(message):
    if message.from_user.id != ADMIN_ID:
        return
    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, "⚠️ Sahi tarika: `/run filename.py`")
        return
    filename = args[1]
    file_path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(file_path):
        bot.reply_to(message, f"❌ File nahi mili!")
        return
    try:
        process = subprocess.Popen(['python', file_path])
        running_processes[filename] = process
        bot.reply_to(message, f"🚀 `{filename}` background me run ho gaya hai!", parse_mode="Markdown")
    except Exception as e:
        bot.reply_to(message, f"❌ Error: {e}")

@bot.message_handler(commands=['status'])
def check_active_status(message):
    if message.from_user.id != ADMIN_ID:
        return
    active = [f for f, p in running_processes.items() if p.poll() is None]
    if not active:
        bot.reply_to(message, "🟢 Hosting bot active hai, par koi doosra bot running nahi hai.")
    else:
        active_str = "\n".join([f"• `{f}`" for f in active])
        bot.reply_to(message, f"⚡ **Running Bots:**\n\n{active_str}", parse_mode="Markdown")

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
    return "Python Hosting Bot is running!"

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    
    # Yahan direct Render ka URL hardcode kar diya hai taaki webhook miss na ho
    RENDER_URL = "https://jo-yewk.onrender.com"
    bot.remove_webhook()
    bot.set_webhook(url=f"{RENDER_URL}/{TOKEN}")
    logger.info(f"Webhook forcibly set to: {RENDER_URL}/{TOKEN}")
    
    app.run(host="0.0.0.0", port=port)
    
