import re
from pathlib import Path
from urllib.parse import urlparse
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.filters import Filter

from config import TEMP_DIR
import database
from states import VideoState
from keyboards import get_video_sources_keyboard, get_main_menu_keyboard, get_cancel_keyboard
from utils.video_downloader import download_video

router = Router()

PLATFORM_NAMES = {
    "tiktok": "TikTok (без водяного знака)",
    "instagram": "Instagram (Reels / Пост)",
    "youtube": "YouTube (Shorts / Видео)"
}


def detect_video_info(text: str) -> tuple[str, str] | None:
    """
    Проверяет, содержит ли текст ссылку на TikTok, Instagram или YouTube.
    Возвращает (название_платформы, чистый_url) или None.
    """
    if not text:
        return None
    match = re.search(r"https?://[^\s<>\"']+", text)
    if not match:
        return None
    url = match.group(0).rstrip(".,;!?:")
    try:
        domain = urlparse(url).netloc.lower()
    except Exception:
        return None

    if any(d in domain for d in ("tiktok.com", "douyin.com")):
        return ("TikTok (без водяного знака)", url)
    if any(d in domain for d in ("instagram.com", "instagr.am", "ig.me")):
        return ("Instagram (Reels / Пост)", url)
    if any(d in domain for d in ("youtube.com", "youtu.be")):
        return ("YouTube (Shorts / Видео)", url)

    return None


class VideoUrlFilter(Filter):
    """Фильтр для автоматического перехвата ссылок на TikTok, Instagram и YouTube."""
    async def __call__(self, message: Message) -> bool | dict:
        if not message.text:
            return False
        info = detect_video_info(message.text)
        if info:
            platform_name, clean_url = info
            return {"platform": platform_name, "video_url": clean_url}
        return False


async def download_and_send_video(message: Message, state: FSMContext, platform: str, url: str):
    """Общая функция загрузки и отправки видео."""
    await state.clear()

    status_msg = await message.answer(
        f"⏳ <b>Обнаружена ссылка на {platform}!</b>\n"
        f"Пожалуйста, подождите, скачиваю и подготавливаю видео...",
        parse_mode="HTML"
    )

    try:
        video_info = await download_video(url, TEMP_DIR)
        video_path = video_info["file_path"]
        title = video_info.get("title", "Видео")
        duration = video_info.get("duration")
        width = video_info.get("width")
        height = video_info.get("height")

        is_tiktok = "TikTok" in platform
        caption = (
            f"🎬 <b>{title[:100]}</b>\n"
            f"📥 Источник: {platform}\n"
            + ("✨ <i>Скачано без водяного знака</i>" if is_tiktok else "")
        )

        size_mb = Path(video_path).stat().st_size / (1024 * 1024)
        status_large_msg = None

        if size_mb > 45.0:
            status_large_msg = await message.answer(
                "⏳ <b>Размер файла достаточно большой, оптимизирую и отправляю видео...</b>\n"
                "<i>Пожалуйста, подождите немного, идёт обработка.</i>",
                parse_mode="HTML"
            )
            # Сжимаем видео для быстрой отправки и компактного размера
            from utils.video_downloader import compress_video
            compressed_file = await compress_video(Path(video_path), max_target_mb=48.0)
            video_path = str(compressed_file)
            size_mb = Path(video_path).stat().st_size / (1024 * 1024)

        from utils.mtproto_sender import is_mtproto_available, send_file_mtproto
        if size_mb > 49.5 and is_mtproto_available():
            # Если даже после оптимизации файл > 50 МБ (например длинный фильм) -> отправляем через MTProto
            await send_file_mtproto(
                chat_id=message.chat.id,
                file_path=video_path,
                caption=caption,
                duration=int(duration) if duration else None,
                width=width,
                height=height
            )
        else:
            # Стандартная быстрая отправка через Aiogram (до 50 МБ)
            video_file = FSInputFile(video_path)
            await message.answer_video(
                video_file,
                caption=caption,
                duration=int(duration) if duration else None,
                width=width,
                height=height,
                parse_mode="HTML"
            )

        if status_large_msg:
            try:
                await status_large_msg.delete()
            except Exception:
                pass

        await database.add_history(
            message.from_user.id,
            "Скачивание видео",
            f"{platform}: {title[:40]}"
        )

        Path(video_path).unlink(missing_ok=True)
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Ошибка при обработке видео: {e}")
        await message.answer(
            "❌ Возникла ошибка, не получится скачать или сконвертировать это видео.\n"
            "Пожалуйста, проверьте ссылку или попробуйте другой ролик.",
            parse_mode="HTML"
        )
    finally:
        try:
            await status_msg.delete()
        except Exception:
            pass
        await message.answer("Главное меню:", reply_markup=get_main_menu_keyboard())


# 1. Меню выбора платформы (кнопки сохранены)
@router.callback_query(F.data == "menu_video")
async def show_video_sources(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.delete()
    await call.message.answer(
        "🎥 <b>Загрузка видео</b>\n\n"
        "Выберите платформу ниже или <b>просто отправьте ссылку прямо в чат</b>:\n"
        "• <b>TikTok:</b> без водяного знака\n"
        "• <b>Instagram:</b> Reels и видеопосты\n"
        "• <b>YouTube:</b> Shorts и видео (до 50 МБ)",
        reply_markup=get_video_sources_keyboard(),
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(F.data.startswith("vid_src:"))
async def choose_video_source(call: CallbackQuery, state: FSMContext):
    source = call.data.split(":")[1]
    source_name = PLATFORM_NAMES.get(source, "видео")

    await state.set_state(VideoState.waiting_for_url)
    await state.update_data(platform=source_name)

    await call.message.delete()
    await call.message.answer(
        f"🔗 <b>Отправьте ссылку на {source_name}:</b>\n\n"
        f"<i>Пример: вставьте ссылку на публикацию или ролик.</i>\n\n"
        f"Для отмены нажмите кнопку ниже.",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await call.answer()


# 2. АВТО-ОПРЕДЕЛЕНИЕ: срабатывает на любую ссылку (в состоянии ожидания или без него)
@router.message(VideoUrlFilter())
async def handle_video_link(message: Message, state: FSMContext, platform: str, video_url: str):
    await download_and_send_video(message, state, platform, video_url)


# 3. Отмена в режиме ожидания ссылки
@router.message(VideoState.waiting_for_url, F.text == "❌ Отмена")
async def cancel_video_waiting(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Действие отменено. Вы в главном меню.", reply_markup=get_main_menu_keyboard())


# 4. Если пользователь в режиме ожидания ссылки написал что-то другое (не ссылку на поддерживаемые платформы)
@router.message(VideoState.waiting_for_url, F.text)
async def invalid_video_url(message: Message):
    await message.answer(
        "⚠️ Это не похоже на поддерживаемую ссылку на видео.\n\n"
        "Пожалуйста, отправьте ссылку на <b>TikTok</b>, <b>Instagram</b> или <b>YouTube</b>, либо нажмите «<b>❌ Отмена</b>».",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
