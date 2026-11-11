from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext

import database
from keyboards import (
    get_main_menu_keyboard,
    get_files_menu_keyboard,
    get_currency_pairs_keyboard,
    get_history_keyboard
)

router = Router()

START_TEXT = (
    "👋 <b>Добро пожаловать в многофункциональный бот-конвертер!</b>\n\n"
    "Здесь вы можете:\n"
    "📁 <b>Работать с файлами:</b>\n"
    "  • Создавать PDF из фото или документов (DOCX, TXT)\n"
    "  • Менять формат и расширение фото (PNG, JPEG, WEBP и др.)\n"
    "  • 🎥 <b>Скачивать видео без водяного знака</b> (TikTok, Instagram, YouTube)\n\n"
    "💱 <b>Конвертировать валюты:</b>\n"
    "  • KGS ↔️ RUB, USD, CNY, KZT по актуальному курсу\n\n"
    "📜 <b>Смотреть историю операций</b>\n\n"
    "<i>Выберите нужный раздел в меню ниже 👇</i>"
)

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(START_TEXT, reply_markup=get_main_menu_keyboard(), parse_mode="HTML")

@router.message(Command("help"))
@router.message(F.text == "ℹ️ Помощь")
async def cmd_help(message: Message, state: FSMContext):
    help_text = (
        "📖 <b>Справка по использованию бота:</b>\n\n"
        "• <b>Сделать PDF:</b> отправьте одно или несколько фото и нажмите кнопку завершения, либо пришлите файл DOCX или TXT.\n"
        "• <b>Поменять расширение фото:</b> пришлите изображение и выберите нужный формат для конвертации.\n"
        "• <b>Скачать видео:</b> выберите источник (TikTok, Instagram, YouTube) и пришлите ссылку. Видео из TikTok сохраняется <b>без водяного знака</b>.\n"
        "• <b>Конвертер валют:</b> выберите пару и укажите сумму для моментального расчёта.\n"
        "• <b>История:</b> просмотр ваших недавних действий в боте.\n\n"
        "Если хотите прервать текущее действие, нажмите кнопку <b>❌ Отмена</b>."
    )
    await message.answer(help_text, reply_markup=get_main_menu_keyboard(), parse_mode="HTML")

@router.message(F.text == "❌ Отмена")
async def cancel_any_action(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Действие отменено. Вы в главном меню.", reply_markup=get_main_menu_keyboard())

@router.callback_query(F.data == "cancel_action")
async def callback_cancel(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("Действие отменено.")
    await call.message.answer("Главное меню:", reply_markup=get_main_menu_keyboard())
    await call.answer()

@router.message(F.text == "📁 Файлы и Форматы")
async def show_files_menu(message: Message):
    await message.answer(
        "📁 <b>Раздел: Файлы и Форматы</b>\n\nВыберите интересующую операцию:",
        reply_markup=get_files_menu_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "menu_files_back")
async def back_to_files_menu(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text(
        "📁 <b>Раздел: Файлы и Форматы</b>\n\nВыберите интересующую операцию:",
        reply_markup=get_files_menu_keyboard(),
        parse_mode="HTML"
    )
    await call.answer()

@router.message(F.text == "💱 Конвертер валют")
async def show_currency_menu(message: Message):
    await message.answer(
        "💱 <b>Конвертер валют</b>\n\nВыберите направление обмена:",
        reply_markup=get_currency_pairs_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "back_to_main")
async def callback_back_to_main(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.delete()
    await call.message.answer(
        "Главное меню:",
        reply_markup=get_main_menu_keyboard()
    )
    await call.answer()

@router.message(F.text == "📜 История")
async def show_history(message: Message):
    rows = await database.get_history(message.from_user.id, limit=10)
    if not rows:
        await message.answer(
            "📜 Ваша история операций пока пуста.",
            reply_markup=get_main_menu_keyboard()
        )
        return

    text = "📜 <b>Ваша история последних операций:</b>\n\n"
    for idx, (action_type, details, created_at) in enumerate(rows, start=1):
        text += f"{idx}. <b>{action_type}</b>\n   ℹ️ {details}\n   🕒 <i>{created_at}</i>\n\n"

    await message.answer(text, reply_markup=get_history_keyboard(), parse_mode="HTML")

@router.callback_query(F.data == "history_clear")
async def clear_user_history(call: CallbackQuery):
    await database.clear_history(call.from_user.id)
    await call.message.edit_text("🗑 Ваша история была успешно очищена.")
    await call.answer("История очищена!")


# Обработка любого другого текста или сообщений вне сценариев
@router.message()
async def unhandled_message_handler(message: Message):
    await message.answer(
        "🤔 Пожалуйста, <b>выберите действие</b> в меню ниже 👇\n\n"
        "💡 <i>Подсказка: вы также можете просто отправить ссылку на видео (TikTok, Instagram, YouTube) прямо в чат, и я сразу скачаю его!</i>",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )


