#!/usr/bin/env python3

"""
Скрипт для инициализации базы данных StudioBook.
Создает все необходимые таблицы и выводит статус выполнения.
"""

# --- Импорты ---
import asyncio
import sys
import os
import logging

# --- Добавление текущей директории в sys.path ---
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# --- Внутренние импорты ---
from database import init_db
from config import DATABASE_URL


# --- Основная асинхронная функция ---
async def main():
    """Основная функция инициализации базы данных"""
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

    try:
        logger.info("Начинаем инициализацию базы данных...")
        logger.info(f"Подключение к: {DATABASE_URL}")

        # Инициализация базы данных
        await init_db()

        logger.info("✅ База данных успешно инициализирована!")
        logger.info("✅ Таблицы созданы")
        logger.info("✅ Начальные услуги добавлены")

    except Exception as e:
        logger.error(f"❌ Ошибка при инициализации базы данных: {e}")
        sys.exit(1)


# --- Точка входа ---
if __name__ == "__main__":
    asyncio.run(main())
