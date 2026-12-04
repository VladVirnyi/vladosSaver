import re
from typing import Optional
from urllib.parse import urlparse
from bot.platforms import PlatformType, PlatformInfo

# Regex patterns for URL extraction and platform matching
URL_REGEX = re.compile(r'https?://[^\s<>"{}|\\^`]+', re.IGNORECASE)

TIKTOK_DOMAINS = {"tiktok.com", "www.tiktok.com", "vm.tiktok.com", "vt.tiktok.com", "m.tiktok.com"}
INSTAGRAM_DOMAINS = {"instagram.com", "www.instagram.com", "instagr.am", "m.instagram.com"}

def extract_url(text: str) -> Optional[str]:
    """Extract the first valid HTTP/HTTPS URL from text."""
    if not text:
        return None
    match = URL_REGEX.search(text.strip())
    if match:
        return match.group(0)
    return None

def clean_url(url: str) -> str:
    """Strip unnecessary tracking params from URL while keeping base URL intact."""
    parsed = urlparse(url)
    cleaned = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
    return cleaned.rstrip("/")

def _matches_domain(domain: str, allowed: set) -> bool:
    """True if domain equals an allowed domain or is a subdomain of one."""
    domain = domain.split(":")[0]
    return any(domain == d or domain.endswith("." + d) for d in allowed)

def detect_platform(url: str) -> PlatformInfo:
    """
    Validate URL and identify the target social media platform.
    """
    if not url:
        return PlatformInfo(PlatformType.UNSUPPORTED, "", "")

    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    path = parsed.path.lower()
    cleaned = clean_url(url)

    # Check TikTok (exact domain or a real subdomain, e.g. "vm.tiktok.com")
    if _matches_domain(domain, TIKTOK_DOMAINS):
        return PlatformInfo(PlatformType.TIKTOK, url, cleaned)

    # Check Instagram
    if _matches_domain(domain, INSTAGRAM_DOMAINS):
        if "/reel/" in path or "/reels/" in path:
            return PlatformInfo(PlatformType.INSTAGRAM_REEL, url, cleaned)
        elif "/p/" in path or "/tv/" in path:
            return PlatformInfo(PlatformType.INSTAGRAM_POST, url, cleaned)
        else:
            # Fallback for generic Instagram link
            return PlatformInfo(PlatformType.INSTAGRAM_POST, url, cleaned)

    return PlatformInfo(PlatformType.UNSUPPORTED, url, cleaned)
