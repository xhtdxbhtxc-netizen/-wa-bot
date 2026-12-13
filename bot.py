import os
import logging
import asyncio
import requests
from flask import Flask
from threading import Thread
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
import base64

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
# بيانات اعتماد Sandbox الخاصة بـ EngageLab
ENGAGELAB_DEV_KEY = "sandbox_demo" 
ENGAGELAB_DEV_SECRET = "sandbox_secret"
# نقطة نهاية API
ENGAGELAB_API_URL = "https://otp.api.engagelab.cc/v1/messages"

app_web = Flask('')
@app_web.route('/')
def home(): return "Bot is alive!"
def run_web(): app_web.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))
def keep_alive(): Thread(target=run_web).start()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 أهلاً بك! أرسل /whatsapp لبدء اختبار التفعيل عبر EngageLab Sandbox.")

async def buy_whatsapp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ جاري إرسال طلب وهمي إلى EngageLab Sandbox...")
    try:
        # الرقم السحري الذي يعيد الكود 123456
        magic_number = "+10000000005" 
        
        # تجهيز الطلب
        auth_str = f"{ENGAGELAB_DEV_KEY}:{ENGAGELAB_DEV_SECRET}"
        auth_b64 = base64.b64encode(auth_str.encode()).decode()
        
        headers = {
            "Authorization": f"Basic {auth_b64}",
            "Content-Type": "application/json"
        }
        payload = {
            "to": magic_number,
            "template": {
                "id": "sandbox-otp-tpl", # قالب جاهز في Sandbox
                "language": "en",
                "params": {}
            }
        }
        
        # إرسال الطلب إلى EngageLab
        res = requests.post(ENGAGELAB_API_URL, json=payload, headers=headers)
        
        if res.status_code == 200:
            data = res.json()
            message_id = data.get("message_id")
            
            await update.message.reply_text(
                f"✅ تم إرسال الطلب بنجاح (وهمي)!\n"
                f"📞 الرقم الوهمي: `{magic_number}`\n"
                f"🔑 كود التحقق الوهمي هو: `123456`\n\n"
                f"*(هذا اختبار لواجهة البرمجة، لم يتم إرسال رسالة حقيقية)*",
                parse_mode='Markdown'
            )
        else:
            await update.message.reply_text(f"❌ فشل الاتصال بـ EngageLab. كود الخطأ: {res.status_code}\n{res.text}")
            
    except Exception as e:
        logging.error(f"Error: {e}")
        await update.message.reply_text(f"❌ حدث خطأ: {e}")

if __name__ == '__main__':
    if not TELEGRAM_TOKEN:
        print("خطأ: تأكد من وجود TELEGRAM_BOT_TOKEN")
    else:
        keep_alive()
        app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CommandHandler("whatsapp", buy_whatsapp))
        print("✅ البوت يعمل الآن...")
        app.run_polling()
