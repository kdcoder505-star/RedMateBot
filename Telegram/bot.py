import os
from flask import Flask, request
import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ================== ENV VARIABLES ==================
TOKEN = os.getenv("TELEGRAM_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not TOKEN:
    raise ValueError("TELEGRAM_TOKEN not set")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY not set")

# ================== FLASK APP ==================
app = Flask(__name__)

# ================== TELEGRAM APP ==================
application = Application.builder().token(TOKEN).build()

# Store user roles
user_roles = {}

# ================== AI RESPONSE FUNCTION ==================
def get_ai_reply(user_text, role):
    system_prompt = {
        "professional": "Reply in a professional and informative way.",
        "comedy": "Reply in a funny and entertaining way.",
        "normal": "Reply normally in a friendly way."
    }.get(role, "Reply normally.")

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "llama3-8b-8192",
        "messages": [
            {"role": "system", "content": system_prompt + " Do not provide any 18+ or adult content."},
            {"role": "user", "content": user_text}
        ]
    }

    response = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers=headers,
        json=data
    )

    return response.json()["choices"][0]["message"]["content"]

# ================== COMMAND HANDLERS ==================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Hello! Choose role:\n"
        "/professional\n"
        "/comedy\n"
        "/normal"
    )

async def set_professional(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_roles[update.effective_user.id] = "professional"
    await update.message.reply_text("✅ Role set to Professional")

async def set_comedy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_roles[update.effective_user.id] = "comedy"
    await update.message.reply_text("😂 Role set to Comedy")

async def set_normal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_roles[update.effective_user.id] = "normal"
    await update.message.reply_text("🙂 Role set to Normal")

# ================== MESSAGE HANDLER ==================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    user_id = update.effective_user.id
    role = user_roles.get(user_id, "normal")

    reply = get_ai_reply(user_text, role)
    await update.message.reply_text(reply)

# ================== ADD HANDLERS ==================
application.add_handler(CommandHandler("start", start))
application.add_handler(CommandHandler("professional", set_professional))
application.add_handler(CommandHandler("comedy", set_comedy))
application.add_handler(CommandHandler("normal", set_normal))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

# ================== WEBHOOK ROUTE ==================
@app.route(f"/{TOKEN}", methods=["POST"])
def webhook():
    update = Update.de_json(request.get_json(force=True), application.bot)
    application.update_queue.put_nowait(update)
    return "ok"

# ================== MAIN ==================
if __name__ == "__main__":
    PORT = int(os.environ.get("PORT", 5000))

    # Set webhook
    webhook_url = os.getenv("WEBHOOK_URL")  # Railway/Render URL
    if webhook_url:
        application.bot.set_webhook(url=f"{webhook_url}/{TOKEN}")

    print("Bot is running with webhook...")
    app.run(host="0.0.0.0", port=PORT)
