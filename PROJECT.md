# Telegram Media Downloader Bot

## Overview

A personal Telegram bot that downloads media from supported social platforms and sends the original file back to the user.

The initial goal is to create a lightweight, reliable and fast bot for personal use and friends. The project should prioritize simplicity, maintainability and stability over unnecessary complexity.

The bot should work similarly to services like uSaver but without ads, unnecessary UI or third-party redirects.

---

# Project Goals

Primary goals:

- Download TikTok videos.
- Download Instagram Reels.
- Download Instagram posts.
- Send downloaded media directly inside Telegram.
- Require only a URL from the user.

Secondary goals:

- High download success rate.
- Fast response time.
- Clean project architecture.
- Easy future extension for additional platforms.

---

# Target Users

Initially:

- Me
- My friends

The bot is NOT intended for public deployment or thousands of concurrent users.

---

# Tech Stack

Language:

- Python 3.12+

Telegram:

- python-telegram-bot

Downloader:

- yt-dlp

HTTP:

- aiohttp

Environment:

- python-dotenv

Logging:

- logging

Dependency manager:

- uv

---

# Architecture

```
Telegram User
        │
        ▼
Telegram Bot
        │
        ▼
Message Handler
        │
        ▼
URL Validation
        │
        ▼
Platform Detection
        │
        ▼
Media Downloader (yt-dlp)
        │
        ▼
Temporary File
        │
        ▼
Telegram Upload
        │
        ▼
Cleanup
```

---

# Supported Platforms (MVP)

## TikTok

- Video

## Instagram

- Reels
- Video posts
- Photo posts

Future:

- YouTube Shorts
- X (Twitter)
- Facebook
- Pinterest

---

# User Flow

### Success

User sends:

https://...

↓

Bot validates URL

↓

Bot detects platform

↓

Bot downloads media

↓

Bot uploads media

↓

Temporary files are deleted

---

### Failure

User sends invalid URL

↓

Bot explains that the link is unsupported.

---

# Functional Requirements

## URL Detection

The bot must automatically detect:

- TikTok
- Instagram

No commands should be required.

---

## Download

The bot should:

- download the highest available quality
- avoid unnecessary re-encoding
- preserve original quality whenever possible

---

## Upload

Bot should:

- send video directly
- send photo if media is an image
- preserve file name when possible

---

## Progress Messages

Example:

⬇️ Downloading...

↓

📤 Uploading...

↓

✅ Done!

---

# Error Handling

Gracefully handle:

- invalid URLs
- unsupported platforms
- download failures
- deleted posts
- private accounts
- Telegram upload failures
- timeout errors

Never crash.

---

# File Handling

Downloaded files must:

- be stored temporarily
- automatically deleted after upload
- never accumulate on disk

---

# Project Structure

```
bot/
│
├── app.py
├── config.py
├── handlers.py
├── downloader.py
├── platforms.py
├── validators.py
├── utils.py
├── logger.py
│
├── downloads/
│
├── requirements.txt
├── .env
└── README.md
```

---

# Configuration

Environment variables:

BOT_TOKEN=

DOWNLOAD_DIRECTORY=

MAX_FILE_SIZE=

LOG_LEVEL=

---

# Code Quality Requirements

- Type hints
- Async-first architecture
- Small functions
- Clear naming
- PEP8
- No duplicated logic
- Minimal dependencies
- SOLID where appropriate

---

# Logging

Log:

- received URL
- detected platform
- download success
- upload success
- errors

Never log sensitive data.

---

# Performance Goals

Average download:

<5 seconds (depending on media)

Memory usage:

Keep low.

No unnecessary background tasks.

---

# Security

- Validate URLs.
- Reject unsupported domains.
- Never execute arbitrary shell commands.
- Never expose bot token.
- Never trust user input.

---

# Future Features

- Download only audio
- Download carousel posts
- Multiple media in one message
- Download stories
- Download YouTube Shorts
- Download Twitter videos
- File caching
- Inline buttons
- Localization
- Docker support
- SQLite statistics
- Admin panel

---

# Out of Scope

Not required for MVP:

- Database
- User accounts
- Authentication
- Payments
- Ads
- Premium subscriptions
- Web interface
- Public hosting
- AI features

---

# Success Criteria

The MVP is considered complete when:

✅ User sends a TikTok link

↓

Bot returns the video.

---

✅ User sends an Instagram Reel

↓

Bot returns the video.

---

✅ User sends an Instagram photo post

↓

Bot returns the image.

---

All temporary files are deleted automatically.

The bot remains stable after repeated usage.

No manual intervention is required.

---

# Development Philosophy

The project should remain:

- simple
- reliable
- maintainable
- modular

Avoid premature optimization.

Avoid overengineering.

Every dependency should have a clear purpose.