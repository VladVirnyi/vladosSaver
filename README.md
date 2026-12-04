# Telegram Media Downloader Bot

Персональний Telegram бот для автоматичного завантаження оригінальних відео та фото з **TikTok** та **Instagram** (Reels, дописи з фото або відео) без реклами та водяних знаків.

---

## 🚀 Особливості (MVP)

- 📌 **Автоматичне розпізнавання посилань**: Не потребує додаткових команд — просто надішли посилання у чат.
- 🎵 **TikTok**: Завантаження відео у максимальній якості.
- 📸 **Instagram**: Завантаження Reels, відео та фото дописів.
- 👥 **Підтримка групових чатів**: У групах бот реагує лише на посилання підтримуваних соцмереж і не спамить у відповідь на звичайні повідомлення.
- 🎬 **Автоматичне виявлення FFmpeg**: Пошук FFmpeg у теці `ffmpeg/` або системному `PATH` для склеювання високоякісних аудіо/відео потоків.
- ⚡ **Автоматичний Fallback**: Якщо FFmpeg відсутній, бот автоматично завантажує однофайловий якісний формат замість падіння з помилкою.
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
├── utils.py        # Утиліти очистки та виявлення FFmpeg
└── logger.py       # Налаштування логування
│
├── downloads/      # Директорія для тимчасових файлів
├── ffmpeg/         # Директорія з бінарними файлами FFmpeg (опціонально)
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
cd vladosSaver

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

### 3. Налаштування FFmpeg (Рекомендовано)

Для склейки роздільних відео- та аудіопотоків високої якості у підтримуваних платформах (наприклад, Instagram Reels):
- Помістіть розпаковані файли FFmpeg (наприклад, `ffmpeg.exe`, `ffprobe.exe`) у папку `ffmpeg/` в корені проєкту (або `ffmpeg/bin/`).
- Також бот автоматично розпізнає FFmpeg, якщо він встановлений у системному `PATH`.
- *Примітка:* Якщо FFmpeg відсутній, бот автоматично завантажуватиме медіафайли у готовому однофайловому форматі without merging.

### 4. Конфігурація `.env`

Скопіюйте `.env.example` у `.env` та вкажіть ваш Telegram Bot Token (отриманий у [@BotFather](https://t.me/BotFather)):

```env
BOT_TOKEN=your_telegram_bot_token_here
DOWNLOAD_DIRECTORY=downloads
MAX_FILE_SIZE=52428800
LOG_LEVEL=INFO
```

### 5. Запуск бота

```bash
python -m bot.app
```

---

## ⚙️ Технологічний стек

- **Python 3.12+**
- **python-telegram-bot** (Async framework)
- **yt-dlp** (Media downloader)
- **FFmpeg** (Об'єднання відео та аудіо потоків високої якості)
- **aiohttp** & **python-dotenv**

---

## 🐳 Деплой на сервер (Docker)

```bash
git clone <repo-url> vladosSaver && cd vladosSaver
cp .env.example .env   # встав свій BOT_TOKEN
docker compose up -d --build
docker compose logs -f   # перегляд логів
```

### Автооновлення

Один раз на сервері:

```bash
sudo bash deploy/install.sh
```

- кожні 5 хвилин сервер перевіряє GitHub і, якщо є нові коміти, перезбирає та перезапускає бота;
- щопонеділка о 04:00 образ перезбирається з нуля, щоб підтягнути свіжий yt-dlp.

Корисні команди:

```bash
systemctl list-timers 'vladossaver-*'           # коли наступна перевірка
journalctl -u vladossaver-update -n 50          # лог оновлень
sudo systemctl start vladossaver-rebuild        # примусово оновити yt-dlp зараз
```

Ручне оновлення: `sudo bash deploy/auto-update.sh`.
FFmpeg встановлюється всередині образу, тека `ffmpeg/` на сервері не потрібна.
