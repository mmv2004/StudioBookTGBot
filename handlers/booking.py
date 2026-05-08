# --- Импорты ---
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from datetime import datetime, date

import re
import database
from utils import BookingStates, is_admin_user
from config import WORK_START_HOUR, WORK_END_HOUR
from keyboards import (
    get_booking_confirmation_keyboard,
    get_main_menu,
    get_services_keyboard,
    get_dynamic_time_keyboard
)
from calendar_app import (
    get_current_month_calendar,
    generate_calendar_keyboard,
    parse_calendar_callback,
    parse_date_callback,
    format_calendar_info,
    get_calendar_legend_keyboard,
    CALENDAR_EMOJI
)


# --- Инициализация роутера ---
router = Router()


# --- Запись на услугу ---
@router.callback_query(F.data.startswith("book_service_"))
async def start_booking(callback: CallbackQuery, state: FSMContext):
    service_id = int(callback.data.split("_")[2])
    await state.update_data(service_id=service_id)

    service = await database.get_service_by_id(service_id)
    legend_items = [
        f"{CALENDAR_EMOJI['today']} - Сегодня",
        f"{CALENDAR_EMOJI['available_day']} - Доступный день",
        f"{CALENDAR_EMOJI['weekend']} - Выходной день",
        f"{CALENDAR_EMOJI['occupied']} - Полностью занято",
        f"{CALENDAR_EMOJI['past']} - Прошедшая дата"
    ]
    legend = "\n".join(legend_items)

    await callback.message.edit_text(
        f"📅 Запись на услугу: {service.name}\n\n{legend}",
        reply_markup=await get_current_month_calendar(service_id)
    )
    await callback.answer()
    await state.set_state(BookingStates.waiting_for_date)


# --- Выбор даты ---
@router.callback_query(F.data.startswith("calendar_"), BookingStates.waiting_for_date)
async def navigate_calendar(callback: CallbackQuery, state: FSMContext):
    result = parse_calendar_callback(callback.data)
    if result:
        year, month, service_id = result
        markup = await generate_calendar_keyboard(year, month, service_id)
        await callback.message.edit_reply_markup(reply_markup=markup)
    await callback.answer()


@router.callback_query(F.data.startswith("date_"), BookingStates.waiting_for_date)
async def select_date(callback: CallbackQuery, state: FSMContext):
    selected_date = parse_date_callback(callback.data)
    if not selected_date:
        await callback.answer("❌ Не удалось выбрать дату", show_alert=True)
        return

    await state.update_data(selected_date=selected_date.isoformat())
    data = await state.get_data()
    service = await database.get_service_by_id(data['service_id'])

    await callback.message.edit_text(
        f"{format_calendar_info(selected_date)}\n"
        f"🎵 Услуга: {service.name}\n\n"
        f"🕒 Выберите время:",
        reply_markup=await get_dynamic_time_keyboard(selected_date, data['service_id'])
    )
    await state.set_state(BookingStates.waiting_for_time)
    await callback.answer()


# --- Выбор времени ---
@router.callback_query(F.data.startswith("time_"), BookingStates.waiting_for_time)
async def select_time(callback: CallbackQuery, state: FSMContext):
    time_str = callback.data.split("_")[1]
    await process_time_selection(callback, state, time_str)


async def process_time_selection(callback: CallbackQuery, state: FSMContext, time_str: str):
    data = await state.get_data()
    selected_date = data['selected_date']
    service_id = data['service_id']

    try:
        datetime_obj = datetime.strptime(f"{selected_date} {time_str}", "%Y-%m-%d %H:%M")
    except ValueError:
        await callback.answer("❌ Неверный формат времени", show_alert=True)
        return

    if not await database.check_time_availability(datetime_obj):
        await callback.answer("❌ Это время уже занято", show_alert=True)
        return

    if datetime_obj < datetime.now():
        await callback.answer("❌ Нельзя выбрать прошедшее время", show_alert=True)
        return

    await state.update_data(selected_time=time_str, datetime_obj=datetime_obj)
    service = await database.get_service_by_id(service_id)

    confirmation = (
        f"✅ Подтверждение записи\n\n"
        f"🎵 Услуга: {service.name}\n"
        f"📅 Дата: {datetime_obj.strftime('%d.%m.%Y')}\n"
        f"🕒 Время: {time_str}\n"
        f"💰 Стоимость: {service.price}\n\n"
        f"Подтвердить запись?"
    )

    await callback.message.edit_text(
        confirmation,
        reply_markup=get_booking_confirmation_keyboard(service_id, selected_date, time_str)
    )
    await state.set_state(BookingStates.confirm_booking)
    await callback.answer()


# --- Подтверждение записи ---
@router.callback_query(F.data.startswith("confirm_booking_"), BookingStates.confirm_booking)
async def confirm_booking(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    service_id = data['service_id']
    datetime_obj = data['datetime_obj']

    client = await database.get_client_by_telegram_id(callback.from_user.id)

    if not await database.check_time_availability(datetime_obj):
        await callback.answer("❌ Это время уже занято! Попробуйте другое", show_alert=True)
        return

    try:
        booking = await database.create_booking(client.id, service_id, datetime_obj)
        service = await database.get_service_by_id(service_id)

        await callback.message.edit_text(
            f"🎉 Запись создана!\n\n"
            f"📋 Номер: #{booking.id}\n"
            f"🎵 {service.name}\n"
            f"📅 {datetime_obj.strftime('%d.%m.%Y')}\n"
            f"🕒 {datetime_obj.strftime('%H:%M')}\n"
            f"💰 {service.price}\n\n"
            f"📞 Мы свяжемся с вами перед записью. Спасибо!"
        )


    except Exception:
        await callback.answer("❌ Ошибка при создании записи", show_alert=True)

    await state.clear()


# --- Навигация и возвраты ---
@router.callback_query(F.data == "cancel_booking")
async def cancel_booking_process(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Запись отменена.")
    is_admin = await is_admin_user(callback.from_user.id)
    await callback.message.answer(
        "Вы можете выбрать другую услугу или вернуться в меню:",
        reply_markup=get_main_menu(is_admin)
    )
    await callback.answer()


@router.callback_query(F.data == "back_to_services")
async def back_to_services(callback: CallbackQuery, state: FSMContext):
    services = await database.get_all_services()
    await callback.message.edit_text(
        "📋 Выберите услугу из списка:",
        reply_markup=get_services_keyboard(services)
    )
    await state.clear()
    await callback.answer()


@router.callback_query(F.data.startswith("back_to_calendar_"), BookingStates.waiting_for_time)
async def back_to_calendar(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    await callback.message.edit_text(
        "📅 Выберите дату записи:",
        reply_markup=await get_current_month_calendar(data['service_id'])
    )
    await state.set_state(BookingStates.waiting_for_date)
    await callback.answer()


# --- Обработка кликов по неактивным датам ---
@router.callback_query(F.data.startswith("past_date"), BookingStates.waiting_for_date)
@router.callback_query(F.data.startswith("occupied_date"), BookingStates.waiting_for_date)
@router.callback_query(F.data.startswith("empty_day"), BookingStates.waiting_for_date)
@router.callback_query(F.data.startswith("weekday_header"), BookingStates.waiting_for_date)
@router.callback_query(F.data.startswith("calendar_header"), BookingStates.waiting_for_date)
async def occupied_date_calendar(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
