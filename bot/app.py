import sys
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters

from bot.config import config
from bot.logger import logger
from bot.handlers import start_command, help_command, handle_message

def main() -> None:
    """Initialize and run the Telegram Media Downloader Bot."""
    try:
        config.validate()
    except ValueError as e:
        logger.critical(f"Configuration error: {e}")
        sys.exit(1)

    logger.info("Initializing Telegram Media Downloader Bot...")

    app = ApplicationBuilder().token(config.bot_token).build()

    # Register handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot started and listening for incoming messages...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
