from telegram import InputMediaPhoto, Update
from telegram.ext import ContextTypes
from telegram.error import TelegramError

from bot.config import config
from bot.logger import logger
from bot.platforms import PlatformType
from bot.validators import extract_url, detect_platform
from bot.downloader import MediaDownloader
from bot.utils import get_file_size, format_file_size, safe_cleanup

downloader = MediaDownloader()

ALBUM_LIMIT = 10

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    welcome_text = (
        "👋 **Вітаю в Telegram Media Downloader Bot!**\n\n"
        "Надішли мені посилання на **TikTok** або **Instagram** (Reels, дописи з фото чи відео), "
        "і я завантажу та надішлю тобі оригінальний медіафайл без реклами чи водяних знаків.\n\n"
        "Просто відправ посилання у чат!"
    )
    if update.message:
        await update.message.reply_text(welcome_text, parse_mode="Markdown")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /help command."""
    help_text = (
        "ℹ️ **Як користуватися ботом:**\n\n"
        "1. Скопіюй посилання на відео або фото з TikTok чи Instagram.\n"
        "2. Встав та надішли його сюди.\n"
        "3. Зачекай кілька секунд — бот завантажить і надішле файл напряму в чат.\n\n"
        "📌 **Підтримувані платформи:**\n"
        "• TikTok (відео)\n"
        "• Instagram Reels\n"
        "• Instagram фото та відео дописи"
    )
    if update.message:
        await update.message.reply_text(help_text, parse_mode="Markdown")

async def send_photos(message, files) -> None:
    """Send photos as albums (Telegram allows 2-10 items per album), or singly if only one."""
    timeouts = {"read_timeout": 60, "write_timeout": 60, "connect_timeout": 60}
    for start in range(0, len(files), ALBUM_LIMIT):
        chunk = files[start:start + ALBUM_LIMIT]
        if len(chunk) == 1:
            await message.reply_photo(photo=chunk[0].read_bytes(), **timeouts)
        else:
            await message.reply_media_group(
                media=[InputMediaPhoto(f.read_bytes()) for f in chunk], **timeouts
            )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Process user messages containing social media links."""
    if not update.message or not update.message.text:
        return

    chat_type = update.effective_chat.type if update.effective_chat else "private"
    is_group_chat = chat_type in ("group", "supergroup")

    user_text = update.message.text.strip()
    raw_url = extract_url(user_text)

    # 1. Check if message contains a valid URL
    if not raw_url:
        if not is_group_chat:
            await update.message.reply_text(
                "⚠️ Будь ласка, надішли дійсне посилання на TikTok або Instagram."
            )
        return

    # 2. Detect Platform
    platform_info = detect_platform(raw_url)
    if platform_info.platform == PlatformType.UNSUPPORTED:
        if not is_group_chat:
            await update.message.reply_text(
                "❌ Ця платформа наразі не підтримується. "
                "Я можу завантажувати медіа лише з **TikTok** та **Instagram**.",
                parse_mode="Markdown"
            )
        return

    logger.info(f"User {update.effective_user.id} sent {platform_info.platform.display_name} URL: {raw_url}")

    # 3. Status: Downloading
    status_msg = await update.message.reply_text(
        f"⬇️ Завантажую з **{platform_info.platform.display_name}**...",
        parse_mode="Markdown"
    )

    download_result = None

    try:
        # 4. Download media
        download_result = await downloader.download(platform_info.cleaned_url)

        # Check total file sizes before upload
        for file_path in download_result.files:
            file_size = get_file_size(file_path)
            if file_size > config.max_file_size:
                raise ValueError(
                    f"Розмір файлу ({format_file_size(file_size)}) перевищує "
                    f"максимальний ліміт для ботів ({format_file_size(config.max_file_size)})."
                )

        # 5. Status: Uploading
        await status_msg.edit_text("📤 Відправляю медіа у чат...", parse_mode="Markdown")

        # 6. Upload files to user
        if download_result.media_type == "photo":
            await send_photos(update.message, download_result.files)
        else:
            for file_path in download_result.files:
                meta = download_result.metadata
                thumb_file = None
                if meta and meta.thumbnail_path and meta.thumbnail_path.exists():
                    thumb_file = open(meta.thumbnail_path, "rb")

                try:
                    with open(file_path, "rb") as media_file:
                        await update.message.reply_video(
                            video=media_file,
                            thumbnail=thumb_file,
                            width=meta.width if meta else None,
                            height=meta.height if meta else None,
                            duration=meta.duration if meta else None,
                            supports_streaming=True,
                            read_timeout=60,
                            write_timeout=60,
                            connect_timeout=60
                        )
                finally:
                    if thumb_file:
                        thumb_file.close()

        # 7. Success cleanup
        await status_msg.delete()
        logger.info(f"Successfully processed URL for user {update.effective_user.id}")

    except PermissionError as pe:
        await status_msg.edit_text(f"🔒 Не вдалося завантажити: {pe}")
    except FileNotFoundError:
        await status_msg.edit_text("❌ Не вдалося знайти медіа: допис видалено або посилання застаріло.")
    except ValueError as ve:
        await status_msg.edit_text(f"⚠️ {str(ve)}")
    except TelegramError as te:
        logger.error(f"Telegram upload error: {te}")
        await status_msg.edit_text("❌ Помилка при надсиланні файлу у Telegram. Спробуйте пізніше.")
    except RuntimeError as re:
        logger.error(f"Runtime error processing URL '{raw_url}': {re}")
        await status_msg.edit_text(f"❌ {str(re)}")
    except Exception as e:
        logger.error(f"Unexpected error processing URL '{raw_url}': {e}", exc_info=True)
        await status_msg.edit_text("❌ Виникла помилка під час завантаження медіа. Спробуйте пізніше.")
    finally:
        # Guarantee session folder cleanup
        if download_result and download_result.session_dir:
            safe_cleanup(download_result.session_dir)
