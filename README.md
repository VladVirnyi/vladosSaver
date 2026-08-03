# Telegram Media Downloader Bot

Персональний Telegram бот для автоматичного завантаження оригінальних відео та фото з **TikTok** та **Instagram** (Reels, дописи з фото або відео) без реклами та водяних знаків.

---

## 🚀 Особливості (MVP)

- 📌 **Автоматичне розпізнавання посилань**: Не потребує додаткових команд — просто надішли посилання у чат.
- 🎵 **TikTok**: Завантаження відео у максимальній якості.
- 📸 **Instagram**: Завантаження Reels, відео та фото дописів.
- ⚡ **Швидкість**: Пряме завантаження без безпосереднього перекодування файлів.
- 🧹 **Автоматична очистка**: Тимчасові файли видаляються одразу після надсилання користувачу.
- 🛡️ **Надійність**: Всі помилки обробляються граціозно без падіння бота.

---

## 📁 Структура проєкту

```text
bot/
│
├── app.py          # Головний файл запуску бота
├── config.py       # Зчитування та валідація змінних оточення
├── handlers.py     # Обробники команд та повідомлень Telegram
├── downloader.py   # Обгортка yt-dlp для завантаження медіа
├── platforms.py    # Визначення типів підтримуваних платформ
├── validators.py   # Витяг посилань та розпізнавання платформи
├── utils.py        # Утиліти очистки та роботи з файлами
└── logger.py       # Налаштування логування
│
├── downloads/      # Директорія для тимчасових файлів
├── requirements.txt
├── .env.example
├── .env
└── README.md
```

---

## 🛠️ Встановлення та запуск

### 1. Клонування проєкту та створення віртуального середовища

```bash
git clone <repository_url>
cd tgbot

python -m venv .venv
# Для Windows PowerShell:
.venv\Scripts\Activate.ps1
# Для Linux/macOS:
source .venv/bin/activate
```

### 2. Встановлення залежностей

```bash
pip install -r requirements.txt
```

### 3. Конфігурація `.env`

Скопіюйте `.env.example` у `.env` та вкажіть ваш Telegram Bot Token (отриманий у [@BotFather](https://t.me/BotFather)):

```env
BOT_TOKEN=your_telegram_bot_token_here
DOWNLOAD_DIRECTORY=downloads
MAX_FILE_SIZE=52428800
LOG_LEVEL=INFO
```

### 4. Запуск бота

```bash
python -m bot.app
```

---

## ⚙️ Технологічний стек

- **Python 3.12+**
- **python-telegram-bot** (Async framework)
- **yt-dlp** (Media downloader)
- **aiohttp** & **python-dotenv**
