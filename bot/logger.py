import logging
import sys
from bot.config import config

def setup_logger() -> logging.Logger:
    """Configure and return the application logger."""
    log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    level = getattr(logging, config.log_level, logging.INFO)

    logging.basicConfig(
        level=level,
        format=log_format,
        datefmt=date_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

    # Reduce noise from third-party libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("telegram").setLevel(logging.INFO)
    logging.getLogger("yt_dlp").setLevel(logging.WARNING)

    return logging.getLogger("MediaDownloaderBot")

logger = setup_logger()
