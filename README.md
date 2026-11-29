# Telegram Converter & Downloader Bot

Telegram-бот на Python (Aiogram 3) для скачивания видео, работы с файлами и конвертации валют.

## Возможности

- Скачивание видео из TikTok (без водяного знака), Instagram (Reels и посты) и YouTube (Shorts и обычные ролики).
- Сборка нескольких фотографий в один PDF и конвертация документов `.docx` и `.txt` в PDF.
- Смена формата изображений между `JPEG`, `PNG`, `WEBP` и `BMP`.
- Конвертация валют в парах `KGS` с `RUB`, `USD`, `CNY` и `KZT` по текущему курсу.
- Сохранение истории операций пользователя в SQLite.

## Быстрый старт

### 1. Виртуальное окружение и зависимости

```bash
cd telegram-converter-bot
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Токен бота

Создайте бота через [@BotFather](https://t.me/BotFather) командой `/newbot`, скопируйте токен и создайте `.env` из шаблона:

```bash
copy .env.example .env
```

Добавьте токен в `.env`:

```env
BOT_TOKEN=123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ
```

### 3. Запуск

```bash
python bot.py
```

## Отправка файлов до 2 ГБ

Стандартный Bot API ограничивает размер файлов 50 МБ. Чтобы отправлять файлы до 2000 МБ, используйте локальный сервер Telegram Bot API:

1. Установите [Docker Desktop](https://www.docker.com/products/docker-desktop/).
2. Получите `TELEGRAM_API_ID` и `TELEGRAM_API_HASH` на [my.telegram.org](https://my.telegram.org) и добавьте их в `.env`.
3. Запустите контейнер:
   ```bash
   docker compose up -d
   ```
4. Укажите в `.env` или `config.py`:
   ```env
   MAX_FILE_SIZE_MB=2000
   LOCAL_BOT_API_URL=http://localhost:8081
   ```
5. Перезапустите `python bot.py`.

## Структура проекта

```text
telegram-converter-bot/
├── bot.py                  # Точка входа и регистрация роутеров
├── config.py               # Переменные окружения и пути
├── database.py             # Работа с SQLite (история операций)
├── keyboards.py            # Reply- и Inline-клавиатуры
├── states.py               # Состояния FSM
├── requirements.txt        # Зависимости
├── .env.example            # Шаблон конфигурации
├── handlers/
│   ├── __init__.py
│   ├── common.py           # /start, /help, меню и история
│   ├── files.py            # Сборка PDF и смена формата фото
│   ├── video.py            # Загрузка видео из TikTok, Instagram, YouTube
│   └── currency.py         # Конвертер валют к KGS
└── utils/
    ├── pdf_converter.py    # Фото и docx/txt в PDF
    ├── image_converter.py  # Конвертация изображений через Pillow
    ├── video_downloader.py # Загрузка видео через yt-dlp
    └── currency_api.py     # Получение курсов валют
```

## Стек

Python 3.10+, Aiogram 3, yt-dlp, Pillow, ReportLab, python-docx, aiosqlite, aiohttp.
