import asyncio
import logging
import os
import shutil
import uuid
from pathlib import Path
import aiohttp
import yt_dlp

from config import MAX_FILE_SIZE_MB

logger = logging.getLogger(__name__)


def get_ffmpeg_path() -> str | None:
    """
    Ищет исполняемый файл ffmpeg в системе:
    1. Системный PATH
    2. Библиотека imageio_ffmpeg (если установлена)
    """
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg

    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass

    return None


async def compress_video(file_path: Path, max_target_mb: float = 48.0) -> Path:
    """
    Сжимает видео через ffmpeg, оптимизируя его для быстрой отправки в Telegram.
    """
    if not file_path.exists():
        return file_path

    size_mb = file_path.stat().st_size / (1024 * 1024)
    if size_mb <= max_target_mb:
        return file_path

    ffmpeg_path = get_ffmpeg_path()
    if not ffmpeg_path:
        return file_path

    compressed_path = file_path.with_name(f"opt_{uuid.uuid4().hex[:6]}.mp4")
    logger.info(f"Сжатие видео {size_mb:.1f} МБ -> целевой размер ~{max_target_mb} МБ...")

    # Оптимизация разрешения до 720p и битрейта для Telegram
    cmd = [
        ffmpeg_path,
        "-y",
        "-i", str(file_path),
        "-vf", "scale='min(1280,iw)':-2",
        "-c:v", "libx264",
        "-crf", "28",
        "-preset", "faster",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(compressed_path)
    ]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL
        )
        await proc.wait()

        if compressed_path.exists() and compressed_path.stat().st_size > 0:
            new_size_mb = compressed_path.stat().st_size / (1024 * 1024)
            logger.info(f"Сжатие завершено: {size_mb:.1f} МБ -> {new_size_mb:.1f} МБ")
            file_path.unlink(missing_ok=True)
            return compressed_path
    except Exception as e:
        logger.warning(f"Ошибка при сжатии видео: {e}")
        if compressed_path.exists():
            compressed_path.unlink(missing_ok=True)

    return file_path


async def try_compress_video(file_path: Path, max_size_mb: float = 48.0) -> Path:
    """Обёртка для сжатия."""
    return await compress_video(file_path, max_target_mb=max_size_mb)


async def _save_stream_to_file(
    session: aiohttp.ClientSession,
    file_url: str,
    output_dir: Path,
    prefix: str,
    title: str,
    duration: int = 0,
    width=None,
    height=None
) -> dict:
    """Скачивает видеопоток по прямой ссылке на диск."""
    unique_id = uuid.uuid4().hex[:8]
    file_path = output_dir / f"{prefix}_{unique_id}.mp4"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Referer": "https://www.tiktok.com/",
    }

    async with session.get(file_url, headers=headers) as resp:
        if resp.status != 200:
            raise ValueError(f"Сервер загрузки видео вернул статус {resp.status}")

        with open(file_path, "wb") as f:
            while True:
                chunk = await resp.content.read(64 * 1024)
                if not chunk:
                    break
                f.write(chunk)

    # Пробуем сжать, если превышает лимит
    file_path = await try_compress_video(file_path, max_size_mb=float(MAX_FILE_SIZE_MB))
    size_mb = file_path.stat().st_size / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        file_path.unlink(missing_ok=True)
        raise ValueError(f"Размер видео ({size_mb:.1f} МБ) превышает установленный лимит ({MAX_FILE_SIZE_MB} МБ).")

    return {
        "file_path": str(file_path),
        "title": title,
        "duration": duration,
        "width": width,
        "height": height,
    }


async def download_tiktok_api(url: str, output_dir: Path) -> dict:
    """
    Скачивает видео с TikTok без водяного знака через цепочку независимых API.
    Обходит блокировки провайдеров и проблему WinError 10061.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Accept": "*/*",
    }
    timeout = aiohttp.ClientTimeout(total=30)

    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        # 1. Попытка через TikWM (GET запрос надежнее POST)
        try:
            async with session.get("https://www.tikwm.com/api/", params={"url": url, "hd": 1}) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    if data.get("code") == 0 and "data" in data:
                        vdata = data["data"]
                        dl_url = vdata.get("hdplay") or vdata.get("play") or vdata.get("wmplay")
                        if dl_url:
                            if dl_url.startswith("/"):
                                dl_url = f"https://www.tikwm.com{dl_url}"
                            return await _save_stream_to_file(
                                session,
                                dl_url,
                                output_dir,
                                "tiktok",
                                title=vdata.get("title") or "TikTok видео",
                                duration=vdata.get("duration") or 0,
                                width=vdata.get("width"),
                                height=vdata.get("height")
                            )
        except Exception as e:
            logger.warning(f"Провайдер TikWM не ответил: {e}")

        # 2. Попытка через Tiklydown API
        try:
            async with session.get("https://api.tiklydown.eu.org/api/download", params={"url": url}) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    video_info = data.get("video", {})
                    dl_url = video_info.get("noWatermark") or video_info.get("watermark")
                    if dl_url:
                        return await _save_stream_to_file(
                            session,
                            dl_url,
                            output_dir,
                            "tiktok",
                            title=data.get("title") or "TikTok видео",
                            duration=0
                        )
        except Exception as e:
            logger.warning(f"Провайдер Tiklydown не ответил: {e}")

        # 3. Попытка через Lovetik API
        try:
            async with session.post("https://lovetik.com/api/ajax/search", data={"query": url}) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    links = data.get("links", [])
                    if links:
                        dl_url = links[0].get("a")
                        if dl_url:
                            return await _save_stream_to_file(
                                session,
                                dl_url,
                                output_dir,
                                "tiktok",
                                title=data.get("desc") or "TikTok видео",
                                duration=0
                            )
        except Exception as e:
            logger.warning(f"Провайдер Lovetik не ответил: {e}")

    raise ValueError("Не удалось получить видео через внешние сервисы TikTok. Серверы временно недоступны или ссылка недействительна.")


def _sync_download(url: str, output_dir: Path) -> dict:
    """Синхронная загрузка через yt-dlp."""
    output_dir.mkdir(parents=True, exist_ok=True)
    unique_id = uuid.uuid4().hex[:8]
    out_template = str(output_dir / f"video_{unique_id}.%(ext)s")

    ffmpeg_path = get_ffmpeg_path()

    ydl_opts = {
        "outtmpl": out_template,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "http_headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
    }

    target_limit = int(MAX_FILE_SIZE_MB)
    video_limit = max(10, int(MAX_FILE_SIZE_MB * 0.8))

    if ffmpeg_path:
        ydl_opts["ffmpeg_location"] = ffmpeg_path
        ydl_opts["format"] = f"best[filesize<{target_limit}M]/bestvideo[filesize<{video_limit}M]+bestaudio/best"
    else:
        # Без ffmpeg: берем поток, где видео и аудио уже объединены
        ydl_opts["format"] = (
            f"best[filesize<{target_limit}M][vcodec!=none][acodec!=none]/"
            "best[ext=mp4][vcodec!=none][acodec!=none]/"
            "b[vcodec!=none][acodec!=none]/"
            "best[vcodec!=none][acodec!=none]/"
            "best"
        )

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)

        file_path = Path(filename)
        if not file_path.exists():
            candidates = list(output_dir.glob(f"video_{unique_id}.*"))
            if candidates:
                file_path = candidates[0]
            else:
                raise FileNotFoundError("Не удалось найти скачанный видеофайл.")

        # Проверка размера
        size_mb = file_path.stat().st_size / (1024 * 1024)
        if size_mb > MAX_FILE_SIZE_MB:
            file_path.unlink(missing_ok=True)
            raise ValueError(f"Размер видео ({size_mb:.1f} МБ) превышает установленный лимит ({MAX_FILE_SIZE_MB} МБ).")

        return {
            "file_path": str(file_path),
            "title": info.get("title", "Видео"),
            "duration": info.get("duration", 0),
            "width": info.get("width"),
            "height": info.get("height"),
        }


async def download_video(url: str, output_dir: Path) -> dict:
    """
    Главная точка входа для скачивания видео (TikTok, YouTube, Instagram).
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    url_lower = url.lower()

    # 1. Для TikTok используем мульти-API без водяного знака и обход блокировок
    if any(d in url_lower for d in ("tiktok.com", "douyin.com")):
        try:
            return await download_tiktok_api(url, output_dir)
        except Exception as e:
            logger.warning(f"Ошибка загрузки TikTok через API: {e}. Пробуем yt-dlp...")
            # Если прямой API дал сбой, пробуем yt-dlp
            try:
                loop = asyncio.get_running_loop()
                return await loop.run_in_executor(None, _sync_download, url, output_dir)
            except Exception:
                # Если и yt-dlp упал, выбрасываем понятную ошибку от API
                raise e

    # 2. YouTube, Instagram и прочие платформы
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _sync_download, url, output_dir)
