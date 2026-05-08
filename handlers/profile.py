# --- Импорты ---
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from datetime import datetime

import database
from keyboards import (
    get_bookings_keyboard,
    get_cancel_confirmation_keyboard,
    get_main_menu,
)
from utils import ProfileStates, is_admin_user


# --- Инициализация роутера ---
router = Router()


# --- Вспомогательная функция: пагинация ---
def paginate(items, page, page_size=3):
    start = page * page_size
    end = start + page_size
    return items[start:end], len(items)


# --- Отображение записей пользователя ---
@router.message(F.text == "📅 Мои записи")
async def show_my_bookings(message: Message, state: FSMContext):
    await state.clear()
    client = await database.get_client_by_telegram_id(message.from_user.id)
    if not client:
        await message.answer("Вы не зарегистрированы. Отправьте /start для регистрации.")
        return

    all_bookings = await database.get_client_bookings(client.id)
    bookings = [b for b in all_bookings if b.datetime >= datetime.now()]

    if not bookings:
        await message.answer("📅 У вас пока нет актуальных записей.")
        return

    page = 0
    await state.update_data(current_page=page)
    current, total = paginate(bookings, page)

    text = "📅 Ваши записи:\n\n"
    for b in current:
        service = await database.get_service_by_id(b.service_id)
        text += (
            f"🔜 Запись #{b.id}\n"
            f"🎵 Услуга: {service.name}\n"
            f"📅 Дата: {b.datetime.strftime('%d.%m.%Y')}\n"
            f"🕒 Время: {b.datetime.strftime('%H:%M')}\n"
            f"💰 Стоимость: {service.price}\n\n"
        )

    cancelable = [b for b in current if b.datetime > datetime.now()]
    keyboard = InlineKeyboardBuilder()

    for b in cancelable:
        keyboard.add(InlineKeyboardButton(
            text=f"❌ Отменить запись #{b.id}",
            callback_data=f"cancel_booking_{b.id}"
        ))
    keyboard.adjust(1)

    nav_buttons = []
    if total > 3:
        if page > 0:
            nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"page_{page - 1}"))
        if (page + 1) * 3 < total:
            nav_buttons.append(InlineKeyboardButton(text="➡️ Вперёд", callback_data=f"page_{page + 1}"))

    if nav_buttons:
        keyboard.row(*nav_buttons)

    await message.answer(text, reply_markup=keyboard.as_markup())
    await state.set_state(ProfileStates.view_bookings)


# --- Отмена записи ---
@router.callback_query(F.data.startswith("cancel_booking_"))
async def request_cancel_booking(callback: CallbackQuery, state: FSMContext):
    booking_id = int(callback.data.split("_")[2])
    booking = await database.get_booking_by_id(booking_id)

    if not booking:
        await callback.answer("Запись не найдена!", show_alert=True)
        return

    client = await database.get_client_by_telegram_id(callback.from_user.id)
    if booking.client_id != client.id:
        await callback.answer("Это не ваша запись!", show_alert=True)
        return

    if booking.datetime < datetime.now():
        await callback.answer("Нельзя отменить прошедшую запись!", show_alert=True)
        return

    service = await database.get_service_by_id(booking.service_id)

    confirmation_text = (
        f"❓ Подтверждение отмены записи\n\n"
        f"📋 Запись #{booking.id}\n"
        f"🎵 Услуга: {service.name}\n"
        f"📅 Дата: {booking.datetime.strftime('%d.%m.%Y')}\n"
        f"🕒 Время: {booking.datetime.strftime('%H:%M')}\n"
        f"💰 Стоимость: {service.price}\n\n"
        f"Вы уверены, что хотите отменить эту запись?"
    )

    await callback.message.edit_text(
        confirmation_text,
        reply_markup=get_cancel_confirmation_keyboard(booking_id)
    )
    await callback.answer()
    await state.set_state(ProfileStates.cancel_booking)


@router.callback_query(F.data.startswith("confirm_cancel_"))
async def confirm_cancel_booking(callback: CallbackQuery, state: FSMContext):
    booking_id = int(callback.data.split("_")[2])

    try:
        booking = await database.get_booking_by_id(booking_id)
        service = await database.get_service_by_id(booking.service_id)

        await database.cancel_booking(booking_id)

        success_text = (
            f"✅ Запись успешно отменена!\n\n"
            f"📋 Запись #{booking.id}\n"
            f"🎵 Услуга: {service.name}\n"
            f"📅 Дата: {booking.datetime.strftime('%d.%m.%Y')}\n"
            f"🕒 Время: {booking.datetime.strftime('%H:%M')}\n\n"
            f"Время освобождено и теперь доступно для других клиентов.\n"
            f"Вы можете записаться на другое время через меню \"📋 Услуги\"."
        )

        is_admin = await is_admin_user(callback.from_user.id)

        await callback.message.edit_text(success_text)

        await callback.answer()
        await state.clear()

    except Exception:
        await callback.answer("❌ Произошла ошибка при отмене записи. Попробуйте позже.", show_alert=True)


# --- Назад к списку записей ---
@router.callback_query(F.data == "back_to_bookings")
async def back_to_bookings(callback: CallbackQuery, state: FSMContext):
    client = await database.get_client_by_telegram_id(callback.from_user.id)
    all_bookings = await database.get_client_bookings(client.id)
    bookings = [b for b in all_bookings if b.datetime >= datetime.now()]

    if not bookings:
        await callback.message.edit_text("📅 У вас пока нет записей.")
        await callback.message.answer("Главное меню:", reply_markup=get_main_menu())
        await callback.answer()
        await state.clear()
        return

    data = await state.get_data()
    page = data.get("current_page", 0)
    await state.update_data(current_page=page)

    current, total = paginate(bookings, page)

    text = "📅 Ваши записи:\n\n"
    for b in current:
        service = await database.get_service_by_id(b.service_id)
        text += (
            f"🔜 Запись #{b.id}\n"
            f"🎵 Услуга: {service.name}\n"
            f"📅 Дата: {b.datetime.strftime('%d.%m.%Y')}\n"
            f"🕒 Время: {b.datetime.strftime('%H:%M')}\n"
            f"💰 Стоимость: {service.price}\n\n"
        )

    cancelable = [b for b in current if b.datetime > datetime.now()]
    keyboard = InlineKeyboardBuilder()

    for b in cancelable:
        keyboard.add(InlineKeyboardButton(
            text=f"❌ Отменить запись #{b.id}",
            callback_data=f"cancel_booking_{b.id}"
        ))
    keyboard.adjust(1)

    nav_buttons = []
    if total > 3:
        if page > 0:
            nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"page_{page - 1}"))
        if (page + 1) * 3 < total:
            nav_buttons.append(InlineKeyboardButton(text="➡️ Вперёд", callback_data=f"page_{page + 1}"))

    if nav_buttons:
        keyboard.row(*nav_buttons)

    await callback.message.edit_text(text, reply_markup=keyboard.as_markup())
    await callback.answer()
    await state.set_state(ProfileStates.view_bookings)


# --- Пагинатор страниц ---
@router.callback_query(F.data.startswith("page_"))
async def paginate_bookings(callback: CallbackQuery, state: FSMContext):
    page = int(callback.data.split("_")[1])
    await state.update_data(current_page=page)
    await back_to_bookings(callback, state)
