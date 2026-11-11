from aiogram.fsm.state import State, StatesGroup

class PDFState(StatesGroup):
    waiting_for_input = State()

class ImageConvertState(StatesGroup):
    waiting_for_image = State()
    waiting_for_format = State()

class VideoState(StatesGroup):
    waiting_for_url = State()

class CurrencyState(StatesGroup):
    waiting_for_amount = State()

