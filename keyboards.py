# --- Импорты ---
from datetime import date

from aiogram.types import (
    KeyboardButton,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardRemove,
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

from calendar_app import get_available_time_slots
from database import BookingStatus


# --- Основное меню ---
def get_main_menu(is_admin: bool = False):
    """Основное меню бота"""
    keyboard = ReplyKeyboardBuilder()
    keyboard.add(KeyboardButton(text="📋 Услуги"))
    keyboard.add(KeyboardButton(text="📅 Мои записи"))
    keyboard.add(KeyboardButton(text="ℹ️ О студии"))
    keyboard.add(KeyboardButton(text="📞 Контакты"))
    if is_admin:
        keyboard.add(KeyboardButton(text="🔑 Админ-панель"))
    keyboard.adjust(2, 2, 1 if is_admin else 0)
    return keyboard.as_markup(resize_keyboard=True)


# --- Клавиатура для запроса номера ---
def get_phone_keyboard():
    """Клавиатура для запроса номера телефона"""
    keyboard = ReplyKeyboardBuilder()
    keyboard.add(KeyboardButton(text="📱 Поделиться номером", request_contact=True))
    keyboard.add(KeyboardButton(text="✍️ Ввести вручную"))
    keyboard.adjust(1, 1)
    return keyboard.as_markup(resize_keyboard=True)


# --- Услуги (инлайн) ---
def get_services_keyboard(services):
    """Инлайн клавиатура с услугами"""
    keyboard = InlineKeyboardBuilder()
    for service in services:
        keyboard.add(
            InlineKeyboardButton(
                text=service.name,
                callback_data=f"service_{service.id}",
            )
        )
    keyboard.adjust(1)
    return keyboard.as_markup()


# --- Подтверждение выбора услуги ---
def get_service_confirmation_keyboard(service_id: int):
    """Клавиатура подтверждения выбора услуги"""
    keyboard = InlineKeyboardBuilder()
    keyboard.add(InlineKeyboardButton(text="📅 Записаться", callback_data=f"book_service_{service_id}"))
    keyboard.add(InlineKeyboardButton(text="🔙 Назад к услугам", callback_data="back_to_services"))
    keyboard.adjust(1)
    return keyboard.as_markup()


# --- Подтверждение записи ---
def get_booking_confirmation_keyboard(service_id: int, date: str, time: str):
    """Клавиатура подтверждения записи"""
    keyboard = InlineKeyboardBuilder()
    keyboard.add(
        InlineKeyboardButton(
            text="✅ Подтвердить",
            callback_data=f"confirm_booking_{service_id}_{date}_{time}",
        )
    )
    keyboard.add(InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_booking"))
    keyboard.adjust(1)
    return keyboard.as_markup()


# --- Управление записями пользователя ---
def get_bookings_keyboard(bookings):
    """Клавиатура для управления записями"""
    keyboard = InlineKeyboardBuilder()
    for booking in bookings:
        keyboard.add(
            InlineKeyboardButton(
                text=f"❌ Отменить запись #{booking.id}",
                callback_data=f"cancel_booking_{booking.id}",
            )
        )
    keyboard.adjust(1)
    return keyboard.as_markup()


# --- Подтверждение отмены записи ---
def get_cancel_confirmation_keyboard(booking_id: int):
    """Клавиатура подтверждения отмены записи"""
    keyboard = InlineKeyboardBuilder()
    keyboard.add(InlineKeyboardButton(text="✅ Да, отменить", callback_data=f"confirm_cancel_{booking_id}"))
    keyboard.add(InlineKeyboardButton(text="❌ Нет, оставить", callback_data="back_to_bookings"))
    keyboard.adjust(1)
    return keyboard.as_markup()


# --- Показ/скрытие меню ---
def get_menu_toggle_keyboard():
    """Клавиатура для отображения скрытого меню"""
    keyboard = ReplyKeyboardBuilder()
    keyboard.add(KeyboardButton(text="📋 Меню"))
    return keyboard.as_markup(resize_keyboard=True)


# --- Пустая клавиатура ---
def get_hidden_keyboard():
    """Скрытая клавиатура"""
    return ReplyKeyboardRemove()


# --- Админ-меню ---
def get_admin_menu():
    """Административное меню"""
    keyboard = InlineKeyboardBuilder()
    keyboard.add(InlineKeyboardButton(text="📋 Все записи", callback_data="admin_all_bookings"))
    keyboard.add(InlineKeyboardButton(text="⚙️ Управление услугами", callback_data="admin_manage_services"))
    keyboard.add(InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_newsletter"))
    keyboard.adjust(1)
    return keyboard.as_markup()


# --- Пагинация записей администратора ---
def format_bookings_page(bookings: list, page: int, page_size: int = 3) -> tuple[str, InlineKeyboardMarkup]:
    bookings = [b for b in bookings if b.status != BookingStatus.CANCELLED]
    total = len(bookings)
    start = page * page_size
    end = start + page_size
    current_page_bookings = bookings[start:end]

    text = "<b>Все текущие записи:</b>\n\n"
    for booking in current_page_bookings:
        client = booking.client
        service = booking.service
        client_info = f"{client.name} ({client.phone})" if client else "неизвестный клиент"
        service_name = service.name if service else "неизвестная услуга"

        text += (
            f"<b>Запись #{booking.id}</b>\n"
            f"  Клиент: {client_info}\n"
            f"  Услуга: {service_name}\n"
            f"  Дата: {booking.datetime.strftime('%d.%m.%Y')}\n"
            f"  Время: {booking.datetime.strftime('%H:%M')}\n"
            f"  Статус: {booking.status.capitalize()}\n\n"
        )

    keyboard = InlineKeyboardBuilder()
    if start > 0:
        keyboard.add(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"admin_page_{page - 1}"))
    if end < total:
        keyboard.add(InlineKeyboardButton(text="➡️ Вперёд", callback_data=f"admin_page_{page + 1}"))
    keyboard.add(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_admin"))
    keyboard.adjust(2)
    return text, keyboard.as_markup()


# --- Управление услугами (админ) ---
def get_admin_services_keyboard(services):
    """Клавиатура управления услугами для админа"""
    keyboard = InlineKeyboardBuilder()
    keyboard.add(InlineKeyboardButton(text="➕ Добавить услугу", callback_data="admin_add_service"))
    for service in services:
        keyboard.add(
            InlineKeyboardButton(
                text=f"✏️ {service.name}",
                callback_data=f"admin_edit_service_{service.id}",
            )
        )
        keyboard.add(
            InlineKeyboardButton(
                text=f"🗑️ Удалить {service.name}",
                callback_data=f"admin_delete_service_{service.id}",
            )
        )
    keyboard.add(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_admin"))
    keyboard.adjust(1)
    return keyboard.as_markup()


# --- Редактирование услуги ---
def get_admin_service_edit_keyboard(service_id: int):
    """Клавиатура редактирования услуги"""
    keyboard = InlineKeyboardBuilder()
    keyboard.add(InlineKeyboardButton(text="📝 Изменить название", callback_data=f"admin_edit_name_{service_id}"))
    keyboard.add(InlineKeyboardButton(text="📄 Изменить описание", callback_data=f"admin_edit_desc_{service_id}"))
    keyboard.add(InlineKeyboardButton(text="💰 Изменить цену", callback_data=f"admin_edit_price_{service_id}"))
    keyboard.add(InlineKeyboardButton(text="🔙 Назад", callback_data="admin_manage_services"))
    keyboard.adjust(1)
    return keyboard.as_markup()


# --- Клавиатура со слотами времени ---
async def get_dynamic_time_keyboard(selected_date: date, service_id: int) -> InlineKeyboardMarkup:
    """
    Генерация клавиатуры с доступными временными слотами для выбранной даты.
    """
    slots = await get_available_time_slots(selected_date)
    builder = InlineKeyboardBuilder()

    for slot in slots:
        time_str = slot.strftime("%H:%M")
        builder.add(InlineKeyboardButton(text=time_str, callback_data=f"time_{time_str}"))

    builder.add(InlineKeyboardButton(text="🔙 Назад", callback_data=f"back_to_calendar_{service_id}"))
    builder.adjust(3)
    return builder.as_markup()
