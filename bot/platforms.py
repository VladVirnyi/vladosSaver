from enum import Enum, auto
from dataclasses import dataclass
from typing import Optional

class PlatformType(Enum):
    TIKTOK = auto()
    INSTAGRAM_REEL = auto()
    INSTAGRAM_POST = auto()
    UNSUPPORTED = auto()

    @property
    def display_name(self) -> str:
        names = {
            PlatformType.TIKTOK: "TikTok",
            PlatformType.INSTAGRAM_REEL: "Instagram Reel",
            PlatformType.INSTAGRAM_POST: "Instagram Post",
            PlatformType.UNSUPPORTED: "Unsupported Platform",
        }
        return names.get(self, "Unknown")

@dataclass
class PlatformInfo:
    platform: PlatformType
    url: str
    cleaned_url: str
