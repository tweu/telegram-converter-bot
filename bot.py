import asyncio
import logging
import sys

# Настройка UTF-8 для корректного вывода смайликов и логов в Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer

from config import BOT_TOKEN, LOCAL_BOT_API_URL
import database
from handlers import common_router, files_router, video_router, currency_router

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

async def main():
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        logger.error(
            "❌ ОШИБКА: BOT_TOKEN не задан!\n"
            "Пожалуйста, откройте файл .env и укажите токен вашего бота от @BotFather."
        )
        sys.exit(1)

    # Инициализация базы данных
    await database.init_db()
    logger.info("База данных SQLite успешно инициализирована.")

    # Инициализация бота и диспетчера
    bot = None
    if LOCAL_BOT_API_URL:
        test_session = AiohttpSession(
            api=TelegramAPIServer.from_base(LOCAL_BOT_API_URL, is_local=True)
        )
        try:
            test_bot = Bot(
                token=BOT_TOKEN,
                session=test_session,
                default=DefaultBotProperties(parse_mode=ParseMode.HTML)
            )
            me = await test_bot.get_me()
            bot = test_bot
            logger.info(f"✅ Успешно подключен локальный сервер Telegram Bot API: {LOCAL_BOT_API_URL} (Бот: @{me.username})")
        except Exception as e:
            logger.warning(
                f"⚠️ Не удалось подключиться к локальному серверу '{LOCAL_BOT_API_URL}':\n"
                f"   Сервер на этом порту не запущен. Переключаюсь на официальные серверы api.telegram.org..."
            )
            await test_session.close()

    if not bot:
        bot = Bot(
            token=BOT_TOKEN,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )
    dp = Dispatcher(storage=MemoryStorage())

    # Регистрация роутеров в правильном порядке
    dp.include_router(video_router)
    dp.include_router(files_router)
    dp.include_router(currency_router)
    dp.include_router(common_router)

    # Проверка и подключение MTProto (Telethon для файлов до 2 ГБ)
    from utils.mtproto_sender import is_mtproto_available, get_telethon_client, close_telethon_client
    if is_mtproto_available():
        await get_telethon_client()
    else:
        logger.info("ℹ️ Режим MTProto не настроен (для файлов > 50 МБ укажите TELEGRAM_API_ID и TELEGRAM_API_HASH в .env).")

    logger.info("Бот запускается и начинает опрос серверов Telegram...")
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        await close_telethon_client()
        logger.info("Сессия бота закрыта.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен пользователем.")

