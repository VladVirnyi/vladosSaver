import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

@dataclass(frozen=True)
class Config:
    """Application configuration container."""
    
    bot_token: str = os.getenv("BOT_TOKEN", "")
    download_dir: Path = BASE_DIR / os.getenv("DOWNLOAD_DIRECTORY", "downloads")
    max_file_size: int = int(os.getenv("MAX_FILE_SIZE", 52428800))  # Default: 50MB limit for Telegram bots
    # Netscape-format cookies of an Instagram account (needed for stories / login-only posts)
    instagram_cookies_file: Path = BASE_DIR / os.getenv("INSTAGRAM_COOKIES_FILE", "secrets/instagram_cookies.txt")
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()

    def validate(self) -> None:
        """Validate critical configuration settings."""
        if not self.bot_token or self.bot_token == "your_telegram_bot_token_here":
            raise ValueError(
                "BOT_TOKEN is not set or contains the default placeholder. "
                "Please configure your BOT_TOKEN in the .env file."
            )
        self.download_dir.mkdir(parents=True, exist_ok=True)

config = Config()
