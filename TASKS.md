# MVP Checklist

## Project setup

- [x] Create repository
- [x] Configure .env
- [x] Install dependencies (`requirements.txt`)

## Telegram

- [x] Create bot (`bot/app.py`)
- [x] Handle incoming messages (`bot/handlers.py`)
- [x] Validate URLs (`bot/validators.py`)

## Downloader

- [x] Integrate yt-dlp (`bot/downloader.py`)
- [x] Detect platform (`bot/platforms.py`, `bot/validators.py`)
- [x] Download TikTok
- [x] Download Instagram Reels
- [x] Download Instagram posts

## Upload

- [x] Send videos
- [x] Send photos
- [x] Delete temporary files (`bot/utils.py`)

## Error handling

- [x] Invalid URL
- [x] Private account
- [x] Download failure
- [x] Upload failure

## Polish

- [x] Logging (`bot/logger.py`)
- [x] Documentation (`PROJECT.md`, `TASKS.md`)
- [x] README (`README.md`)