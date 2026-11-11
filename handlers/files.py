import uuid
from pathlib import Path
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext

from config import TEMP_DIR
import database
from states import PDFState, ImageConvertState
from keyboards import (
    get_pdf_action_keyboard,
    get_main_menu_keyboard,
    get_image_formats_keyboard,
    get_cancel_keyboard
)
from utils.pdf_converter import photos_to_pdf, text_to_pdf, docx_to_pdf
from utils.image_converter import convert_image

router = Router()

# ==================== СОЗДАНИЕ PDF ====================

@router.callback_query(F.data == "menu_pdf")
async def start_pdf_mode(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(PDFState.waiting_for_input)
    await state.update_data(images=[], user_dir=str(TEMP_DIR / f"pdf_{uuid.uuid4().hex[:8]}"))
    
    await call.message.delete()
    await call.message.answer(
        "📄 <b>Режим создания PDF:</b>\n\n"
        "• Отправьте одно или несколько <b>фотографий</b> по очереди.\n"
        "• Либо отправьте текстовый файл (<b>.docx</b> или <b>.txt</b>) для прямой конвертации.\n\n"
        "Когда отправите все нужные фото, нажмите кнопку <b>«✅ Готово, создать PDF»</b>.",
        reply_markup=get_pdf_action_keyboard(),
        parse_mode="HTML"
    )
    await call.answer()

@router.message(PDFState.waiting_for_input, F.photo)
async def handle_pdf_photo(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    user_dir = Path(data.get("user_dir", TEMP_DIR / "misc"))
    user_dir.mkdir(parents=True, exist_ok=True)
    images = data.get("images", [])

    # Скачиваем фото наилучшего качества
    photo = message.photo[-1]
    photo_path = user_dir / f"img_{len(images) + 1}.jpg"
    await bot.download(photo, destination=photo_path)

    images.append(str(photo_path))
    await state.update_data(images=images)

    await message.answer(
        f"📸 Фото #{len(images)} добавлено!\nОтправьте следующее фото или нажмите «<b>✅ Готово, создать PDF</b>».",
        parse_mode="HTML"
    )

@router.message(PDFState.waiting_for_input, F.document)
async def handle_pdf_document(message: Message, state: FSMContext, bot: Bot):
    doc = message.document
    filename = doc.file_name or "document"
    ext = Path(filename).suffix.lower()

    # Если отправлен документ изображения
    if ext in [".jpg", ".jpeg", ".png", ".webp", ".bmp"]:
        data = await state.get_data()
        user_dir = Path(data.get("user_dir", TEMP_DIR / "misc"))
        user_dir.mkdir(parents=True, exist_ok=True)
        images = data.get("images", [])

        img_path = user_dir / f"img_{len(images) + 1}{ext}"
        await bot.download(doc, destination=img_path)
        images.append(str(img_path))
        await state.update_data(images=images)

        await message.answer(
            f"🖼 Файл изображения #{len(images)} добавлен!\nОтправьте еще или нажмите «<b>✅ Готово, создать PDF</b>».",
            parse_mode="HTML"
        )
        return

    # Если это текстовый файл или docx
    if ext in [".txt", ".docx"]:
        status_msg = await message.answer("⏳ Конвертирую документ в PDF...")
        temp_input = TEMP_DIR / f"doc_{uuid.uuid4().hex[:8]}{ext}"
        output_pdf = TEMP_DIR / f"{Path(filename).stem}.pdf"

        try:
            await bot.download(doc, destination=temp_input)

            if ext == ".docx":
                docx_to_pdf(temp_input, output_pdf)
            else:
                with open(temp_input, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                text_to_pdf(content, output_pdf)

            pdf_file = FSInputFile(str(output_pdf), filename=f"{Path(filename).stem}.pdf")
            await message.answer_document(pdf_file, caption="✅ Ваш PDF файл готов!")
            await database.add_history(message.from_user.id, "Создание PDF", f"Конвертирован документ {filename}")

        except Exception as e:
            await message.answer("❌ Возникла ошибка, не получилось сконвертировать файл.")
        finally:
            temp_input.unlink(missing_ok=True)
            output_pdf.unlink(missing_ok=True)
            await status_msg.delete()
            await state.clear()
            await message.answer("Вы вернулись в главное меню.", reply_markup=get_main_menu_keyboard())
        return

    await message.answer("⚠️ Пожалуйста, отправьте фото, файл изображения, либо документ формата .txt или .docx.")

@router.message(PDFState.waiting_for_input, F.text == "✅ Готово, создать PDF")
async def finish_pdf_creation(message: Message, state: FSMContext):
    data = await state.get_data()
    images = data.get("images", [])
    user_dir_str = data.get("user_dir")

    if not images:
        await message.answer("⚠️ Вы не прислали ни одного фото! Пожалуйста, отправьте фото или нажмите «❌ Отмена».")
        return

    status_msg = await message.answer("⏳ Объединяю фотографии в PDF...")
    output_pdf = TEMP_DIR / f"photos_bundle_{uuid.uuid4().hex[:6]}.pdf"

    try:
        photos_to_pdf(images, output_pdf)
        pdf_file = FSInputFile(str(output_pdf), filename="photos.pdf")
        await message.answer_document(
            pdf_file,
            caption=f"✅ Готово! PDF успешно создан из {len(images)} фото."
        )
        await database.add_history(message.from_user.id, "Создание PDF", f"Объединено {len(images)} фото в PDF")
    except Exception as e:
        await message.answer("❌ Возникла ошибка, не получилось создать PDF файл.")
    finally:
        # Очистка временных файлов
        output_pdf.unlink(missing_ok=True)
        if user_dir_str:
            user_dir = Path(user_dir_str)
            for f in user_dir.glob("*"):
                f.unlink(missing_ok=True)
            try:
                user_dir.rmdir()
            except Exception:
                pass
        await status_msg.delete()
        await state.clear()
        await message.answer("Главное меню:", reply_markup=get_main_menu_keyboard())

@router.message(PDFState.waiting_for_input, F.text == "❌ Отмена")
async def cancel_pdf_mode(message: Message, state: FSMContext):
    data = await state.get_data()
    user_dir_str = data.get("user_dir")
    if user_dir_str:
        user_dir = Path(user_dir_str)
        for f in user_dir.glob("*"):
            f.unlink(missing_ok=True)
        try:
            user_dir.rmdir()
        except Exception:
            pass
    await state.clear()
    await message.answer("Создание PDF отменено.", reply_markup=get_main_menu_keyboard())

@router.message(PDFState.waiting_for_input, F.text)
async def invalid_pdf_text_input(message: Message):
    await message.answer(
        "⚠️ Пожалуйста, отправляйте <b>фотографии</b> или файлы (<b>.docx</b>, <b>.txt</b>).\n"
        "Когда закончите, нажмите «<b>✅ Готово, создать PDF</b>» либо «<b>❌ Отмена</b>».",
        reply_markup=get_pdf_action_keyboard(),
        parse_mode="HTML"
    )

# ==================== СМЕНА РАСШИРЕНИЯ ФОТО ====================

@router.callback_query(F.data == "menu_convert_img")
async def start_image_convert_mode(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(ImageConvertState.waiting_for_image)

    await call.message.delete()
    await call.message.answer(
        "🖼 <b>Смена расширения фото / картинки:</b>\n\n"
        "Пришлите фото или картинку для смены формата (как обычное фото или как файл без сжатия).\n\n"
        "Для отмены нажмите кнопку «<b>❌ Отмена</b>».",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await call.answer()

@router.message(ImageConvertState.waiting_for_image, F.text == "❌ Отмена")
async def cancel_image_convert_mode(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Конвертация фото отменена.", reply_markup=get_main_menu_keyboard())

@router.message(ImageConvertState.waiting_for_image, F.text)
async def invalid_image_input(message: Message):
    await message.answer(
        "⚠️ Пожалуйста, пришлите <b>фото / картинку для смены формата</b> либо нажмите кнопку «<b>❌ Отмена</b>».",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )

@router.message(ImageConvertState.waiting_for_image, F.photo)
async def process_img_photo(message: Message, state: FSMContext, bot: Bot):
    photo = message.photo[-1]
    temp_path = TEMP_DIR / f"raw_{uuid.uuid4().hex[:8]}.jpg"
    await bot.download(photo, destination=temp_path)

    await state.update_data(source_image=str(temp_path))
    await state.set_state(ImageConvertState.waiting_for_format)
    await message.answer("Выберите целевой формат для конвертации:", reply_markup=get_image_formats_keyboard())

@router.message(ImageConvertState.waiting_for_image, F.document)
async def process_img_doc(message: Message, state: FSMContext, bot: Bot):
    doc = message.document
    ext = Path(doc.file_name or "image").suffix.lower()
    temp_path = TEMP_DIR / f"raw_{uuid.uuid4().hex[:8]}{ext}"
    await bot.download(doc, destination=temp_path)

    await state.update_data(source_image=str(temp_path))
    await state.set_state(ImageConvertState.waiting_for_format)
    await message.answer("Выберите целевой формат для конвертации:", reply_markup=get_image_formats_keyboard())

@router.callback_query(ImageConvertState.waiting_for_format, F.data.startswith("to_fmt:"))
async def apply_image_format(call: CallbackQuery, state: FSMContext):
    target_format = call.data.split(":")[1]
    data = await state.get_data()
    source_image = data.get("source_image")

    if not source_image or not Path(source_image).exists():
        await call.message.edit_text("❌ Исходный файл не найден. Попробуйте еще раз.")
        await state.clear()
        return

    await call.message.edit_text(f"⏳ Конвертирую в {target_format}...")

    try:
        converted_path = convert_image(source_image, target_format)
        doc_file = FSInputFile(converted_path, filename=f"converted.{target_format.lower()}")
        await call.message.answer_document(
            doc_file,
            caption=f"✅ Фото успешно конвертировано в <b>{target_format}</b>!",
            parse_mode="HTML"
        )
        await database.add_history(
            call.from_user.id,
            "Конвертация фото",
            f"Сконвертировано в формат {target_format}"
        )
        Path(converted_path).unlink(missing_ok=True)
    except Exception as e:
        await call.message.answer("❌ Возникла ошибка, не получилось сконвертировать фото.")
    finally:
        Path(source_image).unlink(missing_ok=True)
        await state.clear()
        await call.message.answer("Главное меню:", reply_markup=get_main_menu_keyboard())
        await call.answer()

