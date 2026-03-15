import logging
import os
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, ConversationHandler, filters
)

# ============================================================
# CONFIGURATION — Railway Variables থেকে নেবে
# ============================================================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8527861388:AAFK6eLB9d4L35WNEem-r4-x4sOhfuT9puA")
ADMIN_ID  = int(os.environ.get("ADMIN_ID", "8448200927"))

UNIPIN_API_URL = os.environ.get("UNIPIN_API_URL", "https://sototahub.store/api/unipintopup")
UNIPIN_API_KEY = os.environ.get("UNIPIN_API_KEY", "API-MIWZQH2525DL5XAN")
CALLBACK_URL   = os.environ.get("CALLBACK_URL", "https://errortopup.top/callback")

# ============================================================
# STATES
# ============================================================
ASK_UID, ASK_CODE = range(2)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


# ============================================================
# /start
# ============================================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = (
        f"🎮 *Free Fire Auto TopUp Bot*\n\n"
        f"স্বাগতম, {user.first_name}! 👋\n\n"
        f"এই bot দিয়ে আপনি UniPin code ব্যবহার করে\n"
        f"Free Fire Diamond TopUp করতে পারবেন।\n\n"
        f"শুরু করতে নিচের বাটনে চাপুন 👇"
    )
    keyboard = [[InlineKeyboardButton("🔥 TopUp শুরু করুন", callback_data="start_topup")]]
    await update.message.reply_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ============================================================
# TopUp শুরু — UID চাওয়া
# ============================================================
async def start_topup(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "📝 *Step 1/2 — Player UID*\n\n"
        "আপনার Free Fire Player UID দিন:\n\n"
        "❌ বাতিল করতে /cancel লিখুন",
        parse_mode="Markdown"
    )
    return ASK_UID


# ============================================================
# UID নেওয়া
# ============================================================
async def get_uid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.text.strip()

    if not uid.isdigit():
        await update.message.reply_text(
            "⚠️ UID শুধু সংখ্যা হতে হবে!\nআবার দিন:"
        )
        return ASK_UID

    context.user_data["uid"] = uid
    await update.message.reply_text(
        f"✅ UID সেট হয়েছে: `{uid}`\n\n"
        f"📝 *Step 2/2 — UniPin Code*\n\n"
        f"এখন UniPin code দিন:\n"
        f"_(উদাহরণ: UPBD-XXXXXXXXXXXXXXXXXX)_\n\n"
        f"❌ বাতিল করতে /cancel লিখুন",
        parse_mode="Markdown"
    )
    return ASK_CODE


# ============================================================
# UniPin Code নেওয়া ও TopUp করা
# ============================================================
async def get_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    code = update.message.text.strip().upper()
    uid  = context.user_data.get("uid")

    # Code format check
    if not (code.startswith("UPBD-") or code.startswith("BDMB-") or len(code) > 5):
        await update.message.reply_text(
            "⚠️ Code format সঠিক নয়!\n"
            "উদাহরণ: `UPBD-XXXXXXXXXXXXXXXXXX`\n\n"
            "আবার দিন:",
            parse_mode="Markdown"
        )
        return ASK_CODE

    # Processing message
    msg = await update.message.reply_text(
        "⏳ *TopUp Processing...*\n\nঅনুগ্রহ করে অপেক্ষা করুন...",
        parse_mode="Markdown"
    )

    # API Call
    order_id = f"TG-{update.effective_user.id}-{update.message.message_id}"
    payload = {
        "api":      UNIPIN_API_KEY,
        "playerid": uid,
        "code":     code,
        "orderid":  order_id,
        "url":      CALLBACK_URL
    }

    try:
        response = requests.post(
            UNIPIN_API_URL,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=15
        )
        result = response.json()
        logger.info(f"API Response: {result}")

        if result.get("status") == "success":
            # ✅ সফল
            await msg.edit_text(
                f"✅ *TopUp Successful!*\n\n"
                f"🎮 Player UID: `{uid}`\n"
                f"💎 Code: `{code}`\n"
                f"📦 Order ID: `{order_id}`\n\n"
                f"Diamond আপনার account এ যোগ হয়ে গেছে! 🎉",
                parse_mode="Markdown"
            )

            # Admin কে notify করুন
            await notify_admin(
                context, uid, code, order_id,
                update.effective_user, "✅ SUCCESS"
            )

        else:
            # ❌ ব্যর্থ
            error_msg = result.get("message", "Unknown error")
            await msg.edit_text(
                f"❌ *TopUp Failed!*\n\n"
                f"কারণ: {error_msg}\n\n"
                f"আবার চেষ্টা করতে /start লিখুন।",
                parse_mode="Markdown"
            )

            # Admin কে notify
            await notify_admin(
                context, uid, code, order_id,
                update.effective_user, f"❌ FAILED: {error_msg}"
            )

    except requests.exceptions.Timeout:
        await msg.edit_text(
            "⚠️ *API Timeout!*\n\n"
            "Server সাড়া দিচ্ছে না।\n"
            "কিছুক্ষণ পর আবার চেষ্টা করুন।",
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Error: {e}")
        await msg.edit_text(
            "⚠️ *Error হয়েছে!*\n\n"
            "কিছু একটা সমস্যা হয়েছে।\n"
            "Admin কে জানান।",
            parse_mode="Markdown"
        )

    # User data clear করুন
    context.user_data.clear()
    return ConversationHandler.END


# ============================================================
# Admin Notification
# ============================================================
async def notify_admin(context, uid, code, order_id, user, status):
    try:
        text = (
            f"📢 *New TopUp Order*\n\n"
            f"👤 User: {user.full_name} (`{user.id}`)\n"
            f"🎮 Player UID: `{uid}`\n"
            f"💎 Code: `{code}`\n"
            f"📦 Order ID: `{order_id}`\n"
            f"📊 Status: {status}"
        )
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=text,
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Admin notify error: {e}")


# ============================================================
# Cancel
# ============================================================
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "❌ বাতিল করা হয়েছে।\n\n"
        "আবার শুরু করতে /start লিখুন।"
    )
    return ConversationHandler.END


# ============================================================
# /status — Admin only
# ============================================================
async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ শুধু Admin ব্যবহার করতে পারবেন।")
        return

    await update.message.reply_text(
        "✅ *Bot Status*\n\n"
        f"🔗 API URL: `{UNIPIN_API_URL}`\n"
        f"🔑 API Key: `{UNIPIN_API_KEY[:10]}...`\n"
        f"🤖 Bot চালু আছে!",
        parse_mode="Markdown"
    )


# ============================================================
# Main
# ============================================================
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Conversation Handler
    conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_topup, pattern="^start_topup$")],
        states={
            ASK_UID:  [MessageHandler(filters.TEXT & ~filters.COMMAND, get_uid)],
            ASK_CODE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_code)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(conv_handler)

    print("🤖 Bot চালু হয়েছে...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
