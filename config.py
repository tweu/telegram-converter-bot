import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")

BASE_DIR = Path(__file__).parent.resolve()
TEMP_DIR = BASE_DIR / os.getenv("TEMP_DIR", "temp_downloads")
DB_PATH = BASE_DIR / os.getenv("DB_PATH", "bot_database.db")

# Настройки MTProto (Telethon) для отправки файлов до 2000 МБ без Docker
API_ID_RAW = os.getenv("TELEGRAM_API_ID", "").strip()
TELEGRAM_API_ID = int(API_ID_RAW) if API_ID_RAW.isdigit() else None
TELEGRAM_API_HASH = os.getenv("TELEGRAM_API_HASH", "").strip() or None

# Максимальный размер файла (в МБ)
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "2000"))
LOCAL_BOT_API_URL = os.getenv("LOCAL_BOT_API_URL", "")

TEMP_DIR.mkdir(parents=True, exist_ok=True)

