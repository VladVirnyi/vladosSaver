import asyncio
import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Literal, Optional
import yt_dlp

from bot.config import config, BASE_DIR
from bot.logger import logger
from bot.utils import generate_unique_id, safe_cleanup, find_ffmpeg_location

MediaType = Literal["video", "photo"]

@dataclass
class DownloadResult:
    files: List[Path]
    media_type: MediaType
    title: Optional[str] = None
    session_dir: Optional[Path] = None

class MediaDownloader:
    """yt-dlp wrapper for downloading media from supported platforms."""

    def __init__(self, download_base_dir: Path = config.download_dir):
        self.download_base_dir = download_base_dir

    async def download(self, url: str) -> DownloadResult:
        """Async wrapper around yt-dlp execution."""
        return await asyncio.to_thread(self._download_sync, url)

    def _download_sync(self, url: str) -> DownloadResult:
        session_id = generate_unique_id()
        session_dir = self.download_base_dir / f"session_{session_id}"
        session_dir.mkdir(parents=True, exist_ok=True)

        out_template = str(session_dir / "%(id)s.%(ext)s")
        ffmpeg_path = find_ffmpeg_location(BASE_DIR)

        # Base yt-dlp options
        ydl_opts = {
            "outtmpl": out_template,
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "max_filesize": config.max_file_size,
            "writethumbnail": False,
            "extract_flat": False,
        }

        if ffmpeg_path:
            logger.info(f"FFmpeg detected at: {ffmpeg_path}")
            ydl_opts["ffmpeg_location"] = ffmpeg_path
            ydl_opts["format"] = "bestvideo+bestaudio/best"
            ydl_opts["merge_output_format"] = "mp4"
        else:
            logger.warning(
                "FFmpeg not found in local ffmpeg/ directory or system PATH. "
                "Attempting fallback to single-file progressive formats."
            )
            ydl_opts["format"] = "b/best"

        try:
            return self._execute_download(url, ydl_opts, session_dir, session_id)
        except yt_dlp.utils.DownloadError as e:
            err_msg = str(e)

            # If error is related to missing FFmpeg and ffmpeg was not detected, try single-file progressive format fallback
            if ("ffmpeg" in err_msg.lower() or "merging" in err_msg.lower()) and not ffmpeg_path:
                logger.info("Retrying download with single-file progressive format fallback...")
                fallback_opts = dict(ydl_opts)
                fallback_opts["format"] = "b/best"
                fallback_opts.pop("merge_output_format", None)
                try:
                    return self._execute_download(url, fallback_opts, session_dir, session_id)
                except Exception as fallback_err:
                    safe_cleanup(session_dir)
                    raise RuntimeError(
                        "Завантаження цього медіа вимагає FFmpeg (для об'єднання відео та аудіо), "
                        "але FFmpeg відсутній. Будь ласка, переконайся, що FFmpeg є у теці ffmpeg/."
                    ) from fallback_err

            safe_cleanup(session_dir)
            if "Private" in err_msg or "login" in err_msg.lower():
                raise PermissionError("This post is private or requires authorization.") from e
            elif "not found" in err_msg.lower() or "404" in err_msg:
                raise FileNotFoundError("The requested media was deleted or not found.") from e
            else:
                raise RuntimeError(f"Download failed: {err_msg}") from e
        except Exception as e:
            safe_cleanup(session_dir)
            raise e

    def _execute_download(
        self, url: str, ydl_opts: dict, session_dir: Path, session_id: str
    ) -> DownloadResult:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            logger.info(f"Extracting info for URL: {url}")
            info = ydl.extract_info(url, download=True)

            if info is None:
                raise ValueError("Could not retrieve media metadata from URL.")

            title = info.get("title") or info.get("description") or "Downloaded Media"

            downloaded_files = [
                f for f in session_dir.iterdir()
                if f.is_file() and not f.name.endswith(".part") and not f.name.endswith(".ytdl")
            ]

            if not downloaded_files:
                raise RuntimeError("No files were saved during download.")

            photo_exts = {".jpg", ".jpeg", ".png", ".webp"}
            is_all_photos = all(f.suffix.lower() in photo_exts for f in downloaded_files)
            media_type: MediaType = "photo" if is_all_photos else "video"

            logger.info(
                f"Successfully downloaded {len(downloaded_files)} file(s) "
                f"as '{media_type}' in session {session_id}"
            )

            return DownloadResult(
                files=downloaded_files,
                media_type=media_type,
                title=title,
                session_dir=session_dir
            )
