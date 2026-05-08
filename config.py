# --- Импорты ---
import os
from dotenv import load_dotenv
from typing import List

# --- Загрузка переменных окружения ---
load_dotenv()

# --- Основные настройки бота ---
BOT_TOKEN = os.getenv('BOT_TOKEN', '')
if not BOT_TOKEN:
    raise ValueError("❌ BOT_TOKEN не указан в .env файле!")

# ID администраторов (через запятую)
ADMIN_IDS_STR = os.getenv('ADMIN_IDS', '')
ADMIN_IDS: List[int] = []

if ADMIN_IDS_STR:
    try:
        ADMIN_IDS = [
            int(admin_id.strip())
            for admin_id in ADMIN_IDS_STR.split(',')
            if admin_id.strip()
        ]
    except ValueError:
        raise ValueError("❌ Неверный формат ADMIN_IDS! Используйте числа через запятую.")

if not ADMIN_IDS:
    raise ValueError("❌ ADMIN_IDS не указаны! Укажите ID администраторов.")

# --- Настройки базы данных PostgreSQL ---
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'studiobook_db')
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'password')

DATABASE_URL = (
    f"postgresql+asyncpg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# --- Настройки логирования ---
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

# --- Настройки рабочего времени студии ---
TIMEZONE = os.getenv('TIMEZONE', 'Europe/Moscow')

WORK_START_HOUR = int(os.getenv('WORK_START_HOUR', '9'))
WORK_END_HOUR = int(os.getenv('WORK_END_HOUR', '21'))
SLOT_DURATION_MINUTES = int(os.getenv('SLOT_DURATION_MINUTES', '60'))
SESSION_DURATION = int(os.getenv('SESSION_DURATION', '60'))

# --- Валидация настроек рабочего времени ---
if not (0 <= WORK_START_HOUR <= 23) or not (0 <= WORK_END_HOUR <= 23):
    raise ValueError("❌ Рабочие часы должны быть в диапазоне от 0 до 23!")

if WORK_START_HOUR >= WORK_END_HOUR:
    raise ValueError("❌ Время начала работы должно быть меньше времени окончания!")

if SLOT_DURATION_MINUTES <= 0:
    raise ValueError("❌ Длительность слота должна быть больше 0!")
