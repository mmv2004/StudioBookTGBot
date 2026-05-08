# --- Описание модуля ---
# Интерактивный календарь для телеграм-бота студии звукозаписи.
# Навигация по месяцам, отображение доступных и занятых дат.

# --- Импорты ---
import calendar
from datetime import date, datetime, timedelta
from typing import List, Optional, Tuple

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

import database
from config import WORK_START_HOUR, WORK_END_HOUR, SLOT_DURATION_MINUTES

# --- Константы календаря ---
MONTH_NAMES = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
]

WEEKDAY_NAMES = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]

CALENDAR_EMOJI = {
    'prev_month': '⬅️',
    'next_month': '➡️',
    'available_day': '📅',
    'today': '🔸',
    'weekend': '🔹',
    'occupied': '❌',
    'past': '⚫'
}


# --- Вспомогательные функции ---
def get_max_slots_per_day() -> int:
    work_hours = WORK_END_HOUR - WORK_START_HOUR
    return (work_hours * 60) // SLOT_DURATION_MINUTES


async def get_available_dates_in_month(year: int, month: int) -> List[date]:
    try:
        first_day = date(year, month, 1)
        last_day = (
            date(year + 1, 1, 1) - timedelta(days=1)
            if month == 12 else
            date(year, month + 1, 1) - timedelta(days=1)
        )

        occupied_dates = await database.get_occupied_dates(first_day, last_day)
        occupied_dates_set = set(occupied_dates)

        available_dates = []
        current_date = max(first_day, date.today())

        while current_date <= last_day:
            if current_date not in occupied_dates_set:
                available_dates.append(current_date)
            current_date += timedelta(days=1)

        return available_dates

    except Exception as e:
        print(f"❌ Ошибка получения доступных дат: {e}")
        return []


def is_weekend(target_date: date) -> bool:
    return target_date.weekday() >= 5


def get_date_emoji(target_date: date, available_dates: List[date]) -> str:
    today = date.today()

    if target_date < today:
        return CALENDAR_EMOJI['past']
    if target_date not in available_dates:
        return CALENDAR_EMOJI['occupied']
    if target_date == today:
        return CALENDAR_EMOJI['today']
    if is_weekend(target_date):
        return CALENDAR_EMOJI['weekend']
    return CALENDAR_EMOJI['available_day']


# --- Основные функции календаря ---
async def generate_calendar_keyboard(
    year: int,
    month: int,
    service_id: int,
    show_back: bool = True
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    available_dates = await get_available_dates_in_month(year, month)
    month_name = MONTH_NAMES[month - 1]

    builder.row(
        InlineKeyboardButton(
            text=f"📅 {month_name} {year}",
            callback_data="calendar_header"
        )
    )

    prev_month, prev_year = (month - 1, year) if month > 1 else (12, year - 1)
    next_month, next_year = (month + 1, year) if month < 12 else (1, year + 1)

    builder.row(
        InlineKeyboardButton(
            text=f"{CALENDAR_EMOJI['prev_month']} {MONTH_NAMES[prev_month - 1]}",
            callback_data=f"calendar_{prev_year}_{prev_month}_{service_id}"
        ),
        InlineKeyboardButton(
            text=f"{MONTH_NAMES[next_month - 1]} {CALENDAR_EMOJI['next_month']}",
            callback_data=f"calendar_{next_year}_{next_month}_{service_id}"
        )
    )

    builder.row(*[
        InlineKeyboardButton(text=weekday, callback_data="weekday_header")
        for weekday in WEEKDAY_NAMES
    ])

    for week in calendar.monthcalendar(year, month):
        week_buttons = []
        for day in week:
            if day == 0:
                week_buttons.append(
                    InlineKeyboardButton(text=" ", callback_data="empty_day")
                )
            else:
                target_date = date(year, month, day)
                if target_date < date.today():
                    button_text = f"{day}{CALENDAR_EMOJI['past']}"
                    callback_data = "past_date"
                elif target_date not in available_dates:
                    button_text = f"{day}{CALENDAR_EMOJI['occupied']}"
                    callback_data = "occupied_date"
                else:
                    emoji = get_date_emoji(target_date, available_dates)
                    button_text = f"{day}{emoji}"
                    callback_data = f"date_{target_date.isoformat()}"

                week_buttons.append(
                    InlineKeyboardButton(text=button_text, callback_data=callback_data)
                )
        builder.row(*week_buttons)

    if show_back:
        builder.row(
            InlineKeyboardButton(
                text="⬅️ Назад", callback_data=f"service_{service_id}"
            )
        )

    return builder.as_markup()


def get_calendar_legend_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="📖 Обозначения в календаре", callback_data="legend_header"
        )
    )

    # Здесь могли бы быть легенды в виде отдельных строк с кнопками, если понадобится.
    return builder.as_markup()


async def get_current_month_calendar(
    service_id: int,
    show_back: bool = True
) -> InlineKeyboardMarkup:
    today = date.today()
    return await generate_calendar_keyboard(today.year, today.month, service_id, show_back)


async def get_next_month_calendar(
    service_id: int,
    show_back: bool = True
) -> InlineKeyboardMarkup:
    today = date.today()
    next_year, next_month = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
    return await generate_calendar_keyboard(next_year, next_month, service_id, show_back)


# --- Обработка callback данных ---
def parse_calendar_callback(callback_data: str) -> Optional[Tuple[int, int, int]]:
    try:
        if callback_data.startswith("calendar_"):
            parts = callback_data.split("_")
            if len(parts) >= 4:
                year = int(parts[1])
                month = int(parts[2])
                service_id = int(parts[3])
                return year, month, service_id
    except (ValueError, IndexError):
        pass
    return None


def parse_date_callback(callback_data: str) -> Optional[date]:
    try:
        if callback_data.startswith("date_"):
            return date.fromisoformat(callback_data[5:])
    except (ValueError, IndexError):
        pass
    return None


# --- Временные слоты ---
async def get_available_time_slots(target_date: date) -> List[datetime]:
    try:
        occupied_times = await database.get_occupied_times(target_date)
        occupied_set = set(occupied_times)

        available_slots = []
        current_time = datetime.combine(target_date, datetime.min.time().replace(hour=WORK_START_HOUR))
        end_time = datetime.combine(target_date, datetime.min.time().replace(hour=WORK_END_HOUR))

        while current_time < end_time:
            if current_time not in occupied_set and current_time > datetime.now():
                available_slots.append(current_time)
            current_time += timedelta(minutes=SLOT_DURATION_MINUTES)

        return available_slots

    except Exception as e:
        print(f"❌ Ошибка получения доступных слотов: {e}")
        return []


def format_calendar_info(target_date: date) -> str:
    weekday_names_full = [
        "понедельник", "вторник", "среда",
        "четверг", "пятница", "суббота", "воскресенье"
    ]
    weekday = weekday_names_full[target_date.weekday()]
    formatted_date = target_date.strftime("%d.%m.%Y")
    return f"📅 Выбранная дата: {formatted_date} ({weekday})"


# --- Экспортируемые функции ---
__all__ = [
    'generate_calendar_keyboard',
    'get_calendar_legend_keyboard',
    'get_current_month_calendar',
    'get_next_month_calendar',
    'parse_calendar_callback',
    'parse_date_callback',
    'get_available_time_slots',
    'format_calendar_info',
    'get_available_dates_in_month',
    'MONTH_NAMES',
    'WEEKDAY_NAMES'
]
