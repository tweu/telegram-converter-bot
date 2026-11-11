from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext

import database
from states import CurrencyState
from keyboards import get_currency_pairs_keyboard, get_main_menu_keyboard, get_cancel_keyboard
from utils.currency_api import convert_currency

router = Router()

CURRENCY_FLAGS = {
    "KGS": "🇰🇬",
    "RUB": "🇷🇺",
    "USD": "🇺🇸",
    "CNY": "🇨🇳",
    "KZT": "🇰🇿"
}

@router.callback_query(F.data.startswith("curr:"))
async def select_currency_pair(call: CallbackQuery, state: FSMContext):
    parts = call.data.split(":")
    from_curr = parts[1]
    to_curr = parts[2]

    await state.set_state(CurrencyState.waiting_for_amount)
    await state.update_data(from_curr=from_curr, to_curr=to_curr)

    from_flag = CURRENCY_FLAGS.get(from_curr, "")
    to_flag = CURRENCY_FLAGS.get(to_curr, "")

    await call.message.delete()
    await call.message.answer(
        f"💱 <b>Конвертация: {from_flag} {from_curr} ➡️ {to_flag} {to_curr}</b>\n\n"
        f"Введите сумму в <b>{from_curr}</b> для пересчёта (например: <code>1000</code> или <code>250.50</code>):",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await call.answer()

@router.message(CurrencyState.waiting_for_amount, F.text == "❌ Отмена")
async def cancel_currency_input(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Действие отменено. Вы в главном меню.", reply_markup=get_main_menu_keyboard())

@router.message(CurrencyState.waiting_for_amount, F.text)
async def process_currency_amount(message: Message, state: FSMContext):
    text = message.text.replace(",", ".").strip()
    
    try:
        amount = float(text)
        if amount <= 0:
            raise ValueError()
    except ValueError:
        await message.answer("⚠️ Пожалуйста, введите положительное число (например: <code>500</code> или <code>120.75</code>).", parse_mode="HTML")
        return

    data = await state.get_data()
    from_curr = data.get("from_curr", "KGS")
    to_curr = data.get("to_curr", "RUB")

    try:
        result, rate = await convert_currency(amount, from_curr, to_curr)
        reverse_rate = 1.0 / rate if rate > 0 else 0

        from_flag = CURRENCY_FLAGS.get(from_curr, "")
        to_flag = CURRENCY_FLAGS.get(to_curr, "")

        resp_text = (
            f"💱 <b>Результат конвертации:</b>\n\n"
            f"💰 <b>{amount:,.2f} {from_flag} {from_curr}</b> = <b>{result:,.2f} {to_flag} {to_curr}</b>\n\n"
            f"📊 <b>Курс обмена:</b>\n"
            f"• 1 {from_curr} = {rate:.4f} {to_curr}\n"
            f"• 1 {to_curr} = {reverse_rate:.4f} {from_curr}"
        )

        history_details = f"{amount:,.2f} {from_curr} ➡️ {result:,.2f} {to_curr}"
        await database.add_history(message.from_user.id, "Конвертация валют", history_details)

        # Клавиатура с быстрыми действиями
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="🔄 Сконвертировать другую сумму", callback_data=f"curr:{from_curr}:{to_curr}"),
                InlineKeyboardButton(text="🔀 Поменять местами", callback_data=f"curr:{to_curr}:{from_curr}")
            ],
            [
                InlineKeyboardButton(text="📊 Другие валюты", callback_data="back_to_currencies")
            ]
        ])

        await message.answer(resp_text, reply_markup=kb, parse_mode="HTML")
        await state.clear()
        await message.answer("Главное меню:", reply_markup=get_main_menu_keyboard())

    except Exception as e:
        await message.answer(f"❌ Ошибка при расчёте курса: {str(e)}")
        await state.clear()
        await message.answer("Главное меню:", reply_markup=get_main_menu_keyboard())

@router.callback_query(F.data == "back_to_currencies")
async def back_to_currencies_list(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text(
        "💱 <b>Конвертер валют</b>\n\nВыберите направление обмена:",
        reply_markup=get_currency_pairs_keyboard(),
        parse_mode="HTML"
    )
    await call.answer()

