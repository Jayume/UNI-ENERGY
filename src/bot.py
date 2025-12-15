import os
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, filters, MessageHandler
from ui.ui_manager import UIManager
from handlers.callback_handlers import callback_handler
from handlers.message_handlers import start_handler, testordine_handler
from handlers.message_handlers import text_message_handler
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    ui = UIManager(app.bot)
    app.bot_data["ui"] = ui

    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("testordine", testordine_handler))
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message_handler))

    print("Bot avviato!")
    app.run_polling()

if __name__ == "__main__":
    main()
