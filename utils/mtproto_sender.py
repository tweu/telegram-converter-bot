import asyncio
import logging
from pathlib import Path

from config import BOT_TOKEN, TELEGRAM_API_ID, TELEGRAM_API_HASH, BASE_DIR

logger = logging.getLogger(__name__)

_telethon_client = None
_telethon_lock = asyncio.Lock()


def is_mtproto_available() -> bool:
    """Проверяет, заданы ли ключи API для работы через MTProto (Telethon)."""
    return bool(TELEGRAM_API_ID and TELEGRAM_API_HASH)


async def get_telethon_client():
    """
    Возвращает подключенный клиент Telethon (синглтон).
    Авторизуется через токен бота и нативный протокол MTProto.
    Позволяет отправлять файлы размером до 2000 МБ (2 ГБ).
    """
    global _telethon_client
    if not is_mtproto_available():
        return None

    async with _telethon_lock:
        if _telethon_client is not None and _telethon_client.is_connected():
            return _telethon_client

        try:
            from telethon import TelegramClient
            from telethon.sessions import MemorySession

            client = TelegramClient(MemorySession(), TELEGRAM_API_ID, TELEGRAM_API_HASH)
            await client.start(bot_token=BOT_TOKEN)
            _telethon_client = client
            me = await client.get_me()
            logger.info(f"Telethon MTProto успешно подключен для @{me.username}! (Лимит файлов: 2000 МБ)")
            return _telethon_client
        except Exception as e:
            logger.error(f"Ошибка подключения Telethon MTProto: {e}")
            return None


async def send_file_mtproto(
    chat_id: int,
    file_path: str,
    caption: str = "",
    duration: int = None,
    width: int = None,
    height: int = None
):
    """
    Отправляет тяжелый файл (до 2000 МБ) через протокол MTProto напрямую в чат.
    """
    client = await get_telethon_client()
    if not client:
        raise RuntimeError(
            "Telethon MTProto не настроен или не смог подключиться. "
            "Проверьте правильность TELEGRAM_API_ID и TELEGRAM_API_HASH."
        )

    attributes = []
    try:
        from telethon.tl.types import DocumentAttributeVideo
        if duration or width or height:
            attributes.append(DocumentAttributeVideo(
                duration=int(duration or 0),
                w=int(width or 0),
                h=int(height or 0),
                supports_streaming=True
            ))
    except Exception:
        pass

    await client.send_file(
        chat_id,
        file_path,
        caption=caption,
        parse_mode="html",
        attributes=attributes if attributes else None,
        supports_streaming=True
    )


async def close_telethon_client():
    """Корректно закрывает сессию Telethon при остановке бота."""
    global _telethon_client
    if _telethon_client and _telethon_client.is_connected():
        try:
            await _telethon_client.disconnect()
            logger.info("Сессия Telethon MTProto закрыта.")
        except Exception:
            pass
        _telethon_client = None

