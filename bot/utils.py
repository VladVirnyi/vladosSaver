import os
import shutil
import uuid
from pathlib import Path
from typing import List, Optional, Union
from bot.logger import logger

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

