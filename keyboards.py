from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Главное меню бота (постоянная клавиатура внизу)."""
    kb = [
        [
            KeyboardButton(text="📁 Файлы и Форматы"),
            KeyboardButton(text="💱 Конвертер валют")
        ],
        [
            KeyboardButton(text="📜 История"),
            KeyboardButton(text="ℹ️ Помощь")
        ]
    ]
    return ReplyKeyboardMarkup(
        keyboard=kb,
        resize_keyboard=True,
        input_field_placeholder="Выберите действие из меню..."
    )

def get_files_menu_keyboard() -> InlineKeyboardMarkup:
    """Меню для работы с файлами и форматами."""
    kb = [
        [InlineKeyboardButton(text="📄 Сделать PDF", callback_data="menu_pdf")],
        [InlineKeyboardButton(text="🖼 Поменять расширение фото", callback_data="menu_convert_img")],
        [InlineKeyboardButton(text="🎥 Скачать видео (TikTok / YT / Insta)", callback_data="menu_video")],
        [InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_main")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_pdf_action_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура для режима сборки PDF из фото."""
    kb = [
        [KeyboardButton(text="✅ Готово, создать PDF")],
        [KeyboardButton(text="❌ Отмена")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def get_image_formats_keyboard() -> InlineKeyboardMarkup:
    """Выбор целевого формата изображения."""
    kb = [
        [
            InlineKeyboardButton(text="JPEG (.jpg)", callback_data="to_fmt:JPEG"),
            InlineKeyboardButton(text="PNG (.png)", callback_data="to_fmt:PNG")
        ],
        [
            InlineKeyboardButton(text="WEBP (.webp)", callback_data="to_fmt:WEBP"),
            InlineKeyboardButton(text="BMP (.bmp)", callback_data="to_fmt:BMP")
        ],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_action")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_video_sources_keyboard() -> InlineKeyboardMarkup:
    """Выбор платформы для скачивания видео."""
    kb = [
        [InlineKeyboardButton(text="🎵 TikTok (без водяного знака)", callback_data="vid_src:tiktok")],
        [InlineKeyboardButton(text="📸 Instagram (Reels / Видео)", callback_data="vid_src:instagram")],
        [InlineKeyboardButton(text="▶️ YouTube (Shorts / Видео)", callback_data="vid_src:youtube")],
        [InlineKeyboardButton(text="🔙 Назад к файлам", callback_data="menu_files_back")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_currency_pairs_keyboard() -> InlineKeyboardMarkup:
    """Выбор валютной пары для конвертации."""
    kb = [
        [
            InlineKeyboardButton(text="🇰🇬 KGS ➡️ 🇷🇺 RUB", callback_data="curr:KGS:RUB"),
            InlineKeyboardButton(text="🇷🇺 RUB ➡️ 🇰🇬 KGS", callback_data="curr:RUB:KGS")
        ],
        [
            InlineKeyboardButton(text="🇰🇬 KGS ➡️ 🇺🇸 USD", callback_data="curr:KGS:USD"),
            InlineKeyboardButton(text="🇺🇸 USD ➡️ 🇰🇬 KGS", callback_data="curr:USD:KGS")
        ],
        [
            InlineKeyboardButton(text="🇰🇬 KGS ➡️ 🇨🇳 CNY", callback_data="curr:KGS:CNY"),
            InlineKeyboardButton(text="🇨🇳 CNY ➡️ 🇰🇬 KGS", callback_data="curr:CNY:KGS")
        ],
        [
            InlineKeyboardButton(text="🇰🇬 KGS ➡️ 🇰🇿 KZT", callback_data="curr:KGS:KZT"),
            InlineKeyboardButton(text="🇰🇿 KZT ➡️ 🇰🇬 KGS", callback_data="curr:KZT:KGS")
        ],
        [InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_main")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_history_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для просмотра/очистки истории."""
    kb = [
        [InlineKeyboardButton(text="🗑 Очистить историю", callback_data="history_clear")],
        [InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_main")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Кнопка быстрой отмены действия."""
    kb = [[KeyboardButton(text="❌ Отмена")]]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

