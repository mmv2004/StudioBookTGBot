# --- Импорты ---
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

import database
from config import ADMIN_IDS
from utils import ServiceSelectionStates
from keyboards import (
    get_services_keyboard,
    get_service_confirmation_keyboard,
    get_main_menu
)


# --- Инициализация роутера ---
router = Router()


# --- Команда /services или кнопка "📋 Услуги" ---
@router.message(F.text == "📋 Услуги" or F.text == "/services")
async def show_services(message: Message, state: FSMContext):
    """Показать список услуг"""
    await state.clear()

    client = await database.get_client_by_telegram_id(message.from_user.id)
    if not client:
        await message.answer("Вы не зарегистрированы. Отправьте /start для регистрации.")
        return

    services = await database.get_all_services()
    if not services:
        await message.answer(
            "К сожалению, услуги временно недоступны. 😔\n"
            "Попробуйте позже или обратитесь к администратору."
        )
        return

    await message.answer(
        "🎵 Наши услуги:\n\n"
        "Выберите интересующую вас услугу для получения подробной информации:",
        reply_markup=get_services_keyboard(services)
    )
    await state.set_state(ServiceSelectionStates.waiting_for_service)


# --- Детали конкретной услуги ---
@router.callback_query(F.data.startswith("service_"))
async def show_service_details(callback: CallbackQuery, state: FSMContext):
    """Показать детали услуги"""
    service_id = int(callback.data.split("_")[1])
    service = await database.get_service_by_id(service_id)

    if not service:
        await callback.answer("Услуга не найдена!", show_alert=True)
        return

    message_text = (
        f"🎵 {service.name}\n\n"
        f"📝 Описание:\n{service.description}\n\n"
        f"💰 Стоимость: {service.price} руб/час\n\n"
        "Хотите записаться на эту услугу?"
    )

    await callback.message.edit_text(
        message_text,
        reply_markup=get_service_confirmation_keyboard(service_id)
    )
    await callback.answer()


# --- Возврат к списку услуг ---
@router.callback_query(F.data == "back_to_services")
async def back_to_services(callback: CallbackQuery, state: FSMContext):
    """Вернуться к списку услуг"""
    services = await database.get_all_services()

    await callback.message.edit_text(
        "🎵 Наши услуги:\n\n"
        "Выберите интересующую вас услугу для получения подробной информации:",
        reply_markup=get_services_keyboard(services)
    )
    await callback.answer()
    await state.set_state(ServiceSelectionStates.waiting_for_service)


# --- Информация о студии ---
@router.message(F.text == "ℹ️ О студии")
async def about_studio(message: Message):
    """Информация о студии"""
    client = await database.get_client_by_telegram_id(message.from_user.id)
    if not client:
        await message.answer("Вы не зарегистрированы. Отправьте /start для регистрации.")
        return

    about_text = (
        "🎵 О нашей студии звукозаписи\n\n"
        "Мы - профессиональная студия звукозаписи с многолетним опытом работы. "
        "Наша команда состоит из опытных звукорежиссеров и музыкантов, которые помогут "
        "воплотить ваши творческие идеи в жизнь.\n\n"
        "🎤 Что мы предлагаем:\n"
        "• Современное оборудование высокого класса\n"
        "• Профессиональные звукорежиссеры\n"
        "• Комфортная атмосфера для творчества\n"
        "• Индивидуальный подход к каждому клиенту\n"
        "• Гибкие цены и удобное расписание\n\n"
        "🏆 Наши достижения:\n"
        "• Более 1000 записанных треков\n"
        "• Работа с известными артистами\n"
        "• Современное оборудование от ведущих брендов\n"
        "• 5 лет успешной работы на рынке\n\n"
        "Мы будем рады помочь вам создать качественную запись!"
    )

    await message.answer(about_text)


# --- Контактная информация ---
@router.message(F.text == "📞 Контакты")
async def contacts(message: Message):
    """Контактная информация"""
    client = await database.get_client_by_telegram_id(message.from_user.id)
    if not client:
        await message.answer("Вы не зарегистрированы. Отправьте /start для регистрации.")
        return

    contacts_text = (
        "📞 Контакты студии звукозаписи\n\n"
        "📍 Адрес: г. Москва, ул. Музыкальная, д. 15, стр. 2\n"
        "🚇 Метро: Парк Культуры (5 минут пешком)\n\n"
        "📱 Телефон: +7 (495) 123-45-67\n"
        "📧 Email: info@studiobook.ru\n"
        "🌐 Сайт: www.studiobook.ru\n\n"
        "🕒 Режим работы:\n"
        "Понедельник - Пятница: 09:00 - 21:00\n"
        "Суббота - Воскресенье: 10:00 - 20:00\n\n"
        "📱 Telegram: @StudioBookBot\n"
        "📷 Instagram: @studiobook_moscow\n"
        "🎵 VK: vk.com/studiobook\n\n"
        "Мы всегда рады ответить на ваши вопросы!"
    )

    await message.answer(contacts_text)
