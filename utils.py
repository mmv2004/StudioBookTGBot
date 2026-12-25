# --- Импорты ---
import re
import logging
from datetime import datetime, date, timedelta
from aiogram.fsm.state import State, StatesGroup
from config import ADMIN_IDS


# --- Проверка администратора ---
async def is_admin_user(user_id: int) -> bool:
    return user_id in ADMIN_IDS


# --- Состояния FSM (StatesGroup) ---

# Регистрация
class RegistrationStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()


# Выбор услуги
class ServiceSelectionStates(StatesGroup):
    waiting_for_service = State()


# Бронирование
class BookingStates(StatesGroup):
    waiting_for_date = State()
    waiting_for_time = State()
    confirm_booking = State()


# Профиль пользователя
class ProfileStates(StatesGroup):
    main_menu = State()
    view_bookings = State()
    cancel_booking = State()


# Администраторские действия
class AdminStates(StatesGroup):
    admin_menu = State()
    view_all_bookings = State()
    manage_services = State()
    waiting_for_service_name = State()
    waiting_for_service_description = State()
    waiting_for_service_price = State()
    waiting_for_edit_value = State()
    waiting_for_newsletter_text = State()
    waiting_for_newsletter_content = State()


# --- Настройка логирования ---
def setup_logging():
    """Настройка логирования"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('bot.log'),
            logging.StreamHandler()
        ]
    )


# --- Валидация и нормализация телефона ---
def validate_phone_number(phone: str) -> bool:
    """Валидация номера телефона"""
    clean_phone = re.sub(r'[^\d+]', '', phone)
    patterns = [
        r'^[+]7\d{10}$',
        r'^[8]\d{10}$',
        r'^[7]\d{10}$',
    ]
    return any(re.match(pattern, clean_phone) for pattern in patterns)


def normalize_phone_number(phone: str) -> str:
    """Нормализация номера телефона к формату +7XXXXXXXXXX"""
    clean_phone = re.sub(r'[^\d+]', '', phone)
    if clean_phone.startswith('+7'):
        return clean_phone
    elif clean_phone.startswith('8'):
        return '+7' + clean_phone[1:]
    elif clean_phone.startswith('7'):
        return '+' + clean_phone
    else:
        return '+' + clean_phone


# --- Валидация и парсинг даты и времени ---
def validate_date_string(date_string: str) -> bool:
    """Валидация строки даты в формате ДД.ММ.ГГГГ"""
    if not re.match(r'\d{2}\.\d{2}\.\d{4}$', date_string):
        return False
    try:
        day, month, year = map(int, date_string.split("."))
        date(year, month, day)
        return True
    except ValueError:
        return False


def parse_date_string(date_string: str) -> date:
    """Парсинг строки даты в объект date"""
    day, month, year = map(int, date_string.split("."))
    return date(year, month, day)


def validate_time_string(time_string: str) -> bool:
    """Валидация строки времени в формате ЧЧ:ММ"""
    if not re.match(r'\d{1,2}:\d{2}$', time_string):
        return False
    try:
        hour, minute = map(int, time_string.split(":"))
        return 0 <= hour <= 23 and 0 <= minute <= 59
    except ValueError:
        return False


# --- Форматирование даты и времени для пользователя ---
def format_datetime_for_user(dt: datetime) -> str:
    return dt.strftime('%d.%m.%Y в %H:%M')


def format_date_for_user(d: date) -> str:
    return d.strftime('%d.%m.%Y')


def get_weekday_name(d: date) -> str:
    weekdays = [
        'понедельник', 'вторник', 'среда', 'четверг',
        'пятница', 'суббота', 'воскресенье'
    ]
    return weekdays[d.weekday()]


# --- Логика доступности времени ---
def is_working_day(d: date) -> bool:
    """Проверить, является ли день рабочим (здесь всегда True)"""
    return True


def get_available_dates(days_ahead: int = 30) -> list:
    """Получить список доступных дат для записи"""
    today = date.today()
    return [
        today + timedelta(days=i)
        for i in range(days_ahead)
        if is_working_day(today + timedelta(days=i))
    ]


def get_time_slots(start_hour: int = 9, end_hour: int = 21, interval_minutes: int = 60) -> list:
    """Получить список временных слотов"""
    if interval_minutes <= 0:
        raise ValueError("Шаг записи должен быть положительным")
    time_slots = []
    current_time = datetime.strptime(f"{start_hour:02d}:00", "%H:%M")
    end_time = datetime.strptime(f"{end_hour:02d}:00", "%H:%M")
    while current_time < end_time:
        time_slots.append(current_time.strftime("%H:%M"))
        current_time += timedelta(minutes=interval_minutes)
    return time_slots


# --- Утилиты для форматирования текста ---
def escape_markdown(text: str) -> str:
    """Экранирование специальных символов Markdown"""
    escape_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#',
                    '+', '-', '=', '|', '{', '}', '.', '!']
    for char in escape_chars:
        text = text.replace(char, f'\\{char}')
    return text


def truncate_text(text: str, max_length: int = 100) -> str:
    """Обрезать текст до указанной длины"""
    return text if len(text) <= max_length else text[:max_length - 3] + "..."


def get_user_friendly_error(error_type: str) -> str:
    """Пользовательское сообщение об ошибке"""
    error_messages = {
        'database_error': 'Произошла ошибка при работе с базой данных. Попробуйте позже.',
        'validation_error': 'Введенные данные некорректны. Проверьте правильность ввода.',
        'booking_conflict': 'Выбранное время уже занято. Выберите другое время.',
        'past_datetime': 'Нельзя записаться на прошедшее время.',
        'outside_working_hours': 'Выбранное время вне рабочих часов студии.',
        'network_error': 'Проблемы с сетью. Проверьте подключение к интернету.',
        'unknown_error': 'Произошла неизвестная ошибка. Обратитесь к администратору.'
    }
    return error_messages.get(error_type, error_messages['unknown_error'])


# --- Логирование действий и ошибок ---
def log_user_action(user_id: int, action: str, details: str = ""):
    logger = logging.getLogger(__name__)
    logger.info(f"User {user_id}: {action}. {details}")


def log_error(error: Exception, context: str = ""):
    logger = logging.getLogger(__name__)
    logger.error(f"Error in {context}: {str(error)}", exc_info=True)


# --- Константы для Telegram-интерфейса ---
MAX_MESSAGE_LENGTH = 4096
MAX_CAPTION_LENGTH = 1024
MAX_CALLBACK_DATA_LENGTH = 64


# --- Эмодзи для интерфейса ---
EMOJI = {
    'music': '🎵',
    'calendar': '📅',
    'clock': '🕒',
    'phone': '📱',
    'check': '✅',
    'cross': '❌',
    'warning': '⚠️',
    'info': 'ℹ️',
    'money': '💰',
    'user': '👤',
    'menu': '📋',
    'back': '🔙',
    'forward': '▶️',
    'settings': '⚙️',
    'admin': '👨‍💼',
    'newsletter': '📢',
    'edit': '✏️',
    'delete': '🗑️',
    'add': '➕',
    'star': '⭐',
    'heart': '❤️',
    'fire': '🔥',
    'party': '🎉'
}
