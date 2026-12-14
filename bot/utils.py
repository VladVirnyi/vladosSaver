import json
import os
import shutil
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Union
from bot.logger import logger

@dataclass
class VideoMetadata:
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[int] = None
    thumbnail_path: Optional[Path] = None

def generate_unique_id() -> str:
    """Generate a unique ID string for isolated temporary download sessions."""
    return str(uuid.uuid4())[:8]

def get_file_size(file_path: Union[str, Path]) -> int:
    """Return the file size in bytes."""
    path = Path(file_path)
    if path.exists() and path.is_file():
        return path.stat().st_size
    return 0

def format_file_size(size_in_bytes: int) -> str:
    """Convert bytes to human-readable string (MB/KB)."""
    if size_in_bytes < 1024:
        return f"{size_in_bytes} B"
    elif size_in_bytes < 1024 * 1024:
        return f"{size_in_bytes / 1024:.1f} KB"
    else:
        return f"{size_in_bytes / (1024 * 1024):.2f} MB"

def find_ffmpeg_location(base_dir: Union[str, Path]) -> Optional[str]:
    """
    Locate FFmpeg binary or directory.
    Priority:
    1. Local project directory: base_dir / "ffmpeg"
    2. Local project bin directory: base_dir / "ffmpeg" / "bin"
    3. System PATH via shutil.which("ffmpeg")
    
    Returns absolute directory path containing FFmpeg binaries if found, else None.
    """
    root_path = Path(base_dir)
    ffmpeg_dir = root_path / "ffmpeg"
    ffmpeg_bin_dir = ffmpeg_dir / "bin"

    candidates = [
        ffmpeg_dir / "ffmpeg.exe",
        ffmpeg_dir / "ffmpeg",
        ffmpeg_bin_dir / "ffmpeg.exe",
        ffmpeg_bin_dir / "ffmpeg",
    ]

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate.parent.resolve())

    if ffmpeg_dir.is_dir():
        for child in ffmpeg_dir.iterdir():
            if child.is_file() and child.stem.lower() == "ffmpeg":
                return str(ffmpeg_dir.resolve())

    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return str(Path(system_ffmpeg).parent.resolve())

    return None

def has_video_stream(media_path: Union[str, Path], base_dir: Union[str, Path]) -> bool:
    """Return False only if ffprobe confirms there is no real video (e.g. audio-only file)."""
    ffmpeg_dir = find_ffmpeg_location(base_dir)
    if not ffmpeg_dir:
        return True
    ffprobe_bin = Path(ffmpeg_dir) / ("ffprobe.exe" if os.name == "nt" else "ffprobe")
    if not ffprobe_bin.exists():
        return True
    res = subprocess.run(
        [str(ffprobe_bin), "-v", "quiet", "-print_format", "json", "-show_streams", str(media_path)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace"
    )
    try:
        streams = json.loads(res.stdout).get("streams", [])
    except ValueError:
        return True
    if not streams:
        return True
    # Cover art embedded in an audio file is reported as a video stream: ignore it
    return any(
        s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")
        for s in streams
    )

def is_faststart(video_path: Union[str, Path]) -> bool:
    """Return True if the MP4 'moov' atom comes before 'mdat' (video can stream instantly)."""
    try:
        with open(video_path, "rb") as f:
            while True:
                header = f.read(8)
                if len(header) < 8:
                    return False
                size = int.from_bytes(header[:4], "big")
                box = header[4:8]
                if box == b"moov":
                    return True
                if box == b"mdat":
                    return False
                if size == 1:
                    size = int.from_bytes(f.read(8), "big")
                    f.seek(size - 16, 1)
                elif size < 8:
                    return False
                else:
                    f.seek(size - 8, 1)
    except OSError:
        return False

def optimize_video_for_mobile(video_path: Union[str, Path], base_dir: Union[str, Path]) -> VideoMetadata:
    """
    Ensures maximum compatibility for mobile Telegram players (iOS/Android):
    1. Verifies codec is H.264 (AVC) and pixel format is yuv420p. Transcodes if needed.
    2. Ensures audio is AAC.
    3. Applies -movflags +faststart so video streams immediately without freezing on 1st frame.
    4. Extracts video dimensions (width, height, duration) and generates a preview thumbnail.
    """
    path = Path(video_path)
    if not path.exists() or not path.is_file():
        return VideoMetadata()

    ffmpeg_dir = find_ffmpeg_location(base_dir)
    if not ffmpeg_dir:
        return VideoMetadata()

    ffmpeg_bin = Path(ffmpeg_dir) / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    ffprobe_bin = Path(ffmpeg_dir) / ("ffprobe.exe" if os.name == "nt" else "ffprobe")

    if not ffmpeg_bin.exists() or not ffprobe_bin.exists():
        return VideoMetadata()

    # 1. Probe video streams
    probe_cmd = [
        str(ffprobe_bin),
        "-v", "quiet",
        "-print_format", "json",
        "-show_streams",
        "-show_format",
        str(path)
    ]
    p = subprocess.run(probe_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        return VideoMetadata()

    try:
        data = json.loads(p.stdout)
    except Exception:
        return VideoMetadata()

    v_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)

    if not v_stream:
        return VideoMetadata()

    vcodec = (v_stream.get("codec_name") or "").lower()
    pix_fmt = (v_stream.get("pix_fmt") or "").lower()
    acodec = (a_stream.get("codec_name") or "").lower() if a_stream else ""

    # Mobile compatibility check: AV1 (av01), VP9 (vp09), HEVC on incompatible setups freeze on mobile
    needs_v_transcode = vcodec not in ("h264", "avc1") or pix_fmt != "yuv420p"
    needs_a_transcode = bool(a_stream and acodec not in ("aac", "mp3"))

    needs_rewrite = needs_v_transcode or needs_a_transcode or not is_faststart(path)

    fixed_path = path.with_name(f"fixed_{path.name}")
    ffmpeg_cmd = [str(ffmpeg_bin), "-y", "-i", str(path)]

    if needs_v_transcode:
        logger.info(f"Transcoding video codec '{vcodec}' ({pix_fmt}) to H.264 (yuv420p) for mobile playback")
        ffmpeg_cmd.extend(["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "23"])
    else:
        ffmpeg_cmd.extend(["-c:v", "copy"])

    if needs_a_transcode:
        logger.info(f"Transcoding audio codec '{acodec}' to AAC for mobile playback")
        ffmpeg_cmd.extend(["-c:a", "aac", "-b:a", "128k"])
    else:
        ffmpeg_cmd.extend(["-c:a", "copy"])

    # Always ensure +faststart
    ffmpeg_cmd.extend(["-movflags", "+faststart", str(fixed_path)])

    if not needs_rewrite:
        logger.info("Video is already mobile-compatible, skipping FFmpeg rewrite")

    try:
        res = subprocess.run(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE) if needs_rewrite else None
        if res is not None and res.returncode == 0 and fixed_path.exists():
            path.unlink(missing_ok=True)
            fixed_path.rename(path)

            # Re-probe for updated dimensions/duration
            p_updated = subprocess.run(probe_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if p_updated.returncode == 0:
                data = json.loads(p_updated.stdout)
                v_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    except Exception as e:
        logger.warning(f"FFmpeg optimization failed: {e}")
        safe_cleanup(fixed_path)

    width = int(v_stream.get("width", 0)) if v_stream and v_stream.get("width") else None
    height = int(v_stream.get("height", 0)) if v_stream and v_stream.get("height") else None
    duration = None
    if data.get("format", {}).get("duration"):
        try:
            duration = int(float(data["format"]["duration"]))
        except Exception:
            pass

    # Generate thumbnail
    thumb_path = path.with_name(f"thumb_{path.stem}.jpg")
    thumb_cmd = [
        str(ffmpeg_bin),
        "-y",
        "-ss", "00:00:01",
        "-i", str(path),
        "-vframes", "1",
        "-q:v", "2",
        str(thumb_path)
    ]
    try:
        thumb_res = subprocess.run(thumb_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        final_thumb = thumb_path if thumb_res.returncode == 0 and thumb_path.exists() else None
    except Exception:
        final_thumb = None

    return VideoMetadata(width=width, height=height, duration=duration, thumbnail_path=final_thumb)

def safe_cleanup(path: Union[str, Path]) -> None:
    """
    Safely delete a file or directory.
    Prevents errors from halting the application during cleanup.
    """
    try:
        p = Path(path)
        if p.is_file():
            p.unlink(missing_ok=True)
            logger.debug(f"Deleted file: {p}")
        elif p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
            logger.debug(f"Deleted directory: {p}")
    except Exception as e:
        logger.warning(f"Failed to clean up path '{path}': {e}")

def cleanup_old_sessions(download_dir: Union[str, Path], max_age_seconds: int) -> int:
    """
    Delete leftover session folders/files in download_dir older than max_age_seconds.
    Normally each session is removed right after sending; this catches leftovers
    from crashes or restarts. Returns the number of removed entries.
    """
    import time
    root = Path(download_dir)
    if not root.is_dir():
        return 0
    now = time.time()
    removed = 0
    for entry in root.iterdir():
        try:
            if now - entry.stat().st_mtime > max_age_seconds:
                safe_cleanup(entry)
                removed += 1
        except OSError:
            continue
    if removed:
        logger.info(f"Cleanup: removed {removed} stale item(s) from {root}")
    return removed
