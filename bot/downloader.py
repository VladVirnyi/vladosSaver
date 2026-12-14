import asyncio
import html
import json
import os
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import List, Literal, Optional
import yt_dlp

from bot.config import config, BASE_DIR
from bot.logger import logger
from bot.utils import (
    generate_unique_id,
    safe_cleanup,
    find_ffmpeg_location,
    optimize_video_for_mobile,
    has_video_stream,
    VideoMetadata
)

MediaType = Literal["video", "photo"]

# Helper regex to clean ANSI escape sequences from error strings
ANSI_CLEANER = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

def clean_ansi(text: str) -> str:
    """Remove ANSI escape color codes from error messages."""
    return ANSI_CLEANER.sub('', text).strip()

@dataclass
class DownloadResult:
    files: List[Path]
    media_type: MediaType
    title: Optional[str] = None
    session_dir: Optional[Path] = None
    metadata: Optional[VideoMetadata] = None

class MediaDownloader:
    """yt-dlp wrapper with fallback and mobile optimization support for downloading media."""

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

        # Base yt-dlp options (with no_color to avoid ANSI codes in output)
        ydl_opts = {
            "outtmpl": out_template,
            "quiet": True,
            "no_warnings": True,
            "no_color": True,
            "noplaylist": True,
            "max_filesize": config.max_file_size,
            "writethumbnail": False,
            "extract_flat": False,
            "concurrent_fragment_downloads": 4,
            "socket_timeout": 20,
        }

        is_instagram = "instagram.com" in url or "instagr.am" in url
        is_tiktok = "tiktok.com" in url
        if is_instagram and config.instagram_cookies_file.is_file():
            ydl_opts["cookiefile"] = str(config.instagram_cookies_file)

        if ffmpeg_path:
            logger.info(f"FFmpeg detected at: {ffmpeg_path}")
            ydl_opts["ffmpeg_location"] = ffmpeg_path
            # Prioritize H.264 (AVC) and AAC for 100% mobile Telegram compatibility
            ydl_opts["format"] = (
                "bestvideo[vcodec^=avc1]+bestaudio[acodec^=mp4a]/"
                "bestvideo[vcodec^=avc]+bestaudio[acodec^=mp4a]/"
                "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
                "bestvideo+bestaudio/best"
            )
            if is_tiktok:
                # TikTok serves video+audio in one file: take ready H.264 to avoid slow transcoding.
                # The "download" format is watermarked, so it must never win over clean H.265.
                ydl_opts["format"] = "best[vcodec~='^(avc|h264)'][format_id!=download]/" + ydl_opts["format"]
            ydl_opts["merge_output_format"] = "mp4"
            ydl_opts["postprocessor_args"] = {
                "Merger": ["-movflags", "+faststart"]
            }
        else:
            logger.warning(
                "FFmpeg not found in local ffmpeg/ directory or system PATH. "
                "Attempting fallback to single-file progressive formats."
            )
            ydl_opts["format"] = "b[ext=mp4]/b/best"

        try:
            return self._execute_download(url, ydl_opts, session_dir, session_id)
        except yt_dlp.utils.DownloadError as e:
            raw_err_msg = clean_ansi(str(e))
            err_msg_lower = raw_err_msg.lower()

            # Handle TikTok extraction errors ("Unable to extract universal data for rehydration", etc.)
            if is_tiktok:
                logger.info(f"TikTok extraction error detected. Attempting TikWM fallback for URL: {url}")
                try:
                    return self._download_tiktok_fallback(url, session_dir, session_id)
                except Exception as tt_err:
                    logger.warning(f"TikTok fallback failed: {tt_err}")
                    if "/photo/" in url or "/photo/" in err_msg_lower:
                        safe_cleanup(session_dir)
                        raise RuntimeError("Не вдалося завантажити фото з цієї публікації TikTok.") from tt_err

            # Handle Instagram photo posts ("There is no video in this post")
            if is_instagram and ("there is no video in this post" in err_msg_lower or "no video" in err_msg_lower):
                logger.info(f"Instagram photo post detected. Attempting photo fallback for URL: {url}")
                try:
                    return self._download_instagram_photo_fallback(url, session_dir, session_id)
                except Exception as photo_err:
                    logger.warning(f"Photo fallback failed: {photo_err}")
                    safe_cleanup(session_dir)
                    raise RuntimeError("У цьому дописі Instagram лише фото, і їх не вдалося завантажити.") from photo_err

            # Handle missing FFmpeg error fallback
            if ("ffmpeg" in err_msg_lower or "merging" in err_msg_lower) and not ffmpeg_path:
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
            if any(k in err_msg_lower for k in ("cookies", "unreachable", "authentication", "login", "private")):
                if "/stories/" in url:
                    msg = "Сторіз Instagram доступні лише з авторизацією, а cookies бота не налаштовані або застаріли."
                else:
                    msg = "Допис приватний або Instagram вимагає авторизацію."
                raise PermissionError(msg) from e
            elif "not found" in err_msg_lower or "404" in err_msg_lower:
                raise FileNotFoundError("The requested media was deleted or not found.") from e
            else:
                clean_msg = raw_err_msg.replace("ERROR: ", "").strip()
                raise RuntimeError(f"Download failed: {clean_msg}") from e
        except Exception as e:
            safe_cleanup(session_dir)
            raise e

    def _download_tiktok_fallback(
        self, url: str, session_dir: Path, session_id: str
    ) -> DownloadResult:
        """Fallback extractor for TikTok videos and photo posts using TikWM API."""
        api_url = "https://www.tikwm.com/api/?" + urllib.parse.urlencode({"url": url, "hd": 1})
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        }

        req = urllib.request.Request(api_url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("code") != 0:
                raise RuntimeError(f"TikWM API error: {data.get('msg')}")

            # Photo posts: "play" holds only the background music, so take the images
            images = data.get("data", {}).get("images")
            if images:
                return self._download_tiktok_photos(
                    images, data["data"].get("title"), session_dir, session_id
                )

            play_url = data.get("data", {}).get("play") or data.get("data", {}).get("wmplay")
            if not play_url:
                raise RuntimeError("TikWM did not return a valid video URL.")

            if play_url.startswith("//"):
                play_url = "https:" + play_url
            elif not play_url.startswith("http"):
                play_url = "https://www.tikwm.com" + play_url

            vid_id = data.get("data", {}).get("id") or f"tiktok_{session_id}"
            title = data.get("data", {}).get("title") or "TikTok Video"
            out_path = session_dir / f"{vid_id}.mp4"

            vid_headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "Referer": "https://www.tiktok.com/",
            }
            vid_req = urllib.request.Request(play_url, headers=vid_headers)
            with urllib.request.urlopen(vid_req, timeout=30) as vid_resp:
                video_bytes = vid_resp.read()
                if not video_bytes:
                    raise RuntimeError("Downloaded TikTok video stream is empty.")
                out_path.write_bytes(video_bytes)

        if not has_video_stream(out_path, BASE_DIR):
            raise RuntimeError("TikWM returned audio only, no video or photos.")

        # Optimize for mobile streaming & extract metadata
        metadata = optimize_video_for_mobile(out_path, BASE_DIR)

        logger.info(f"Successfully downloaded TikTok video via fallback for session {session_id}")

        return DownloadResult(
            files=[out_path],
            media_type="video",
            title=title,
            session_dir=session_dir,
            metadata=metadata
        )

    def _download_tiktok_photos(
        self, image_urls: List[str], title: Optional[str], session_dir: Path, session_id: str
    ) -> DownloadResult:
        """Download every image of a TikTok photo post, keeping the original order."""
        # Drop anything a failed yt-dlp attempt left behind (e.g. the music track)
        for leftover in session_dir.iterdir():
            safe_cleanup(leftover)

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Referer": "https://www.tiktok.com/",
        }
        files = []
        for i, img_url in enumerate(image_urls):
            req = urllib.request.Request(img_url, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as resp:
                image_bytes = resp.read()
            if not image_bytes:
                raise RuntimeError(f"TikTok image {i + 1} is empty.")
            out_path = session_dir / f"photo_{i:03d}.jpg"
            out_path.write_bytes(image_bytes)
            files.append(out_path)

        logger.info(f"Successfully downloaded {len(files)} TikTok photo(s) for session {session_id}")
        return DownloadResult(
            files=files,
            media_type="photo",
            title=title or "TikTok Photo",
            session_dir=session_dir
        )

    def _download_instagram_photo_fallback(
        self, url: str, session_dir: Path, session_id: str
    ) -> DownloadResult:
        """Fallback extractor for Instagram photo/image posts."""
        shortcode_match = re.search(r'/(?:p|reel|reels)/([A-Za-z0-9_-]+)', url)
        shortcode = shortcode_match.group(1) if shortcode_match else url.strip("/").split("/")[-1]

        target_url = f"https://vxinstagram.com/p/{shortcode}"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

        req = urllib.request.Request(target_url, headers=headers)
        downloaded_files = []

        with urllib.request.urlopen(req, timeout=15) as resp:
            html_content = resp.read().decode("utf-8", errors="ignore")
            og_images = re.findall(r'<meta\s+property="og:image"\s+content="([^"]+)"', html_content)

            for i, img_url in enumerate(og_images):
                clean_url = html.unescape(img_url).replace("\\u0026", "&")
                img_req = urllib.request.Request(clean_url, headers=headers)
                with urllib.request.urlopen(img_req, timeout=15) as img_resp:
                    data = img_resp.read()
                    if data:
                        out_path = session_dir / f"{shortcode}_{i}.jpg"
                        out_path.write_bytes(data)
                        downloaded_files.append(out_path)

        if not downloaded_files:
            raise RuntimeError("Could not extract photos from Instagram post.")

        logger.info(
            f"Successfully downloaded {len(downloaded_files)} photo(s) via fallback for session {session_id}"
        )

        return DownloadResult(
            files=downloaded_files,
            media_type="photo",
            title=f"Instagram Photo {shortcode}",
            session_dir=session_dir
        )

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

            metadata = None
            if media_type == "video":
                # TikTok photo posts may yield only the music track: let the fallback fetch the photos
                if "tiktok.com" in url and not any(has_video_stream(f, BASE_DIR) for f in downloaded_files):
                    raise yt_dlp.utils.DownloadError("TikTok post has no video stream (photo post)")

                # Ensure all video files are fully compatible with mobile devices
                for vid_file in downloaded_files:
                    metadata = optimize_video_for_mobile(vid_file, BASE_DIR)

            logger.info(
                f"Successfully downloaded {len(downloaded_files)} file(s) "
                f"as '{media_type}' in session {session_id}"
            )

            return DownloadResult(
                files=downloaded_files,
                media_type=media_type,
                title=title,
                session_dir=session_dir,
                metadata=metadata
            )
