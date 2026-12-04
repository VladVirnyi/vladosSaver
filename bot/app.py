import asyncio
import sys
from telegram.ext import Application, ApplicationBuilder, CommandHandler, MessageHandler, filters

from bot.config import config
from bot.logger import logger
from bot.handlers import start_command, help_command, handle_message
from bot.utils import cleanup_old_sessions

CLEANUP_INTERVAL_SECONDS = 30 * 60   # check every 30 minutes
MAX_FILE_AGE_SECONDS = 60 * 60       # delete anything older than 1 hour

async def _cleanup_loop() -> None:
    """Periodically remove stale files from the downloads directory."""
    while True:
        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)
        await asyncio.to_thread(cleanup_old_sessions, config.download_dir, MAX_FILE_AGE_SECONDS)

async def _post_init(app: Application) -> None:
    # Clear leftovers from previous runs, then keep cleaning in the background
    await asyncio.to_thread(cleanup_old_sessions, config.download_dir, 0)
    app.create_task(_cleanup_loop())

def main() -> None:
    """Initialize and run the Telegram Media Downloader Bot."""
    try:
        config.validate()
    except ValueError as e:
        logger.critical(f"Configuration error: {e}")
        sys.exit(1)

    logger.info("Initializing Telegram Media Downloader Bot...")

    app = ApplicationBuilder().token(config.bot_token).post_init(_post_init).build()

    # Register handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot started and listening for incoming messages...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
