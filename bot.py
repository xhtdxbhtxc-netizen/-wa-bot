import os
import logging
from flask import Flask
from threading import Thread
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from getsms import GetSMSClient, GetSMSError
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
SMS_API_KEY = os.getenv("SMS_API_KEY")

# --- خدعة إبقاء البوت مستيقظاً (Web Server) ---
app_web = Flask('')

@app_web.route('/')
def home():
    return "Bot is alive!"

def run_web():
    app_web.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))

def keep_alive():
    t = Thread(target=run_web)
    t.start()
# -----------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 أهلاً بك في بوت تفعيل الواتساب!\n"
        "لطلب رقم جديد، أرسل الأمر:\n"
        "/whatsapp"
    )

async def buy_whatsapp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ جاري طلب رقم واتساب، يرجى الانتظار...")
    try:
        sms_client = GetSMSClient(api_key=SMS_API_KEY) 
        requests_list = sms_client.request_number("WhatsApp")
        if not requests_list:
            await update.message.reply_text("❌ لا توجد أرقام متاحة حالياً. حاول لاحقاً.")
            return

        req = requests_list[0]
        number = req['mdn']
        request_id = req['id']

        await update.message.reply_text(
            f"📞 رقمك هو: `{number}`\n\n"
            f"الرجاء فتح واتساب وإدخال هذا الرقم لطلب كود التفعيل.\n"
            f"سأنتظر وصول الكود لمدة 15 دقيقة...",
            parse_mode='Markdown'
        )

        sms = sms_client.wait_for_sms(request_id, timeout=900)
        if sms:
            await update.message.reply_text(
                f"✅ تم استلام الكود!\n\n"
                f"🔑 كود التفعيل: `{sms['pin']}`",
                parse_mode='Markdown'
            )
        else:
            await update.message.reply_text("⌛ انتهت المهلة ولم يصل الكود.")
            try:
                sms_client.reject(request_id)
            except Exception:
                pass
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        await update.message.reply_text(f"❌ حدث خطأ: {e}")

if __name__ == '__main__':
    if not TELEGRAM_TOKEN:
        print("خطأ: يرجى وضع توكن تيليجرام في متغيرات البيئة أولاً")
    else:
        keep_alive() 
        app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CommandHandler("whatsapp", buy_whatsapp))
        print("✅ البوت يعمل الآن...")
        app.run_polling()
