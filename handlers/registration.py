# --- Импорты ---
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext

import re
import database
from config import ADMIN_IDS
from utils import RegistrationStates
from keyboards import (
    get_main_menu,
    get_phone_keyboard,
    get_menu_toggle_keyboard,
    get_admin_menu,
    get_hidden_keyboard
)


# --- Инициализация роутера ---
router = Router()


# --- Команда /start ---
@router.message(CommandStart())
async def start_command(message: Message, state: FSMContext):
    """Обработчик команды /start"""
    await state.clear()
    client = await database.get_client_by_telegram_id(message.from_user.id)
    is_admin = message.from_user.id in ADMIN_IDS

    if client:
        await message.answer(
            f"Добро пожаловать обратно, {client.name}! 🎵\n\n"
            "Выберите действие из меню ниже:",
            reply_markup=get_main_menu(is_admin=is_admin)
        )
    else:
        await message.answer(
            "🎵 Добро пожаловать в студию звукозаписи! 🎵\n\n"
            "Для начала работы нам нужно зарегистрировать вас.\n"
            "Как вас зовут?",
            reply_markup=get_hidden_keyboard()
        )
        await state.set_state(RegistrationStates.waiting_for_name)


# --- Регистрация - ввод данных ---
@router.message(RegistrationStates.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    """Обработка ввода имени"""
    if not message.text or len(message.text.strip()) < 2:
        await message.answer("Пожалуйста, введите корректное имя (минимум 2 символа):")
        return

    name = message.text.strip()
    await state.update_data(name=name)

    await message.answer(
        f"Приятно познакомиться, {name}! 😊\n\n"
        "Теперь нам нужен ваш номер телефона для связи.\n"
        "Вы можете поделиться им через кнопку или ввести вручную:",
        reply_markup=get_phone_keyboard()
    )
    await state.set_state(RegistrationStates.waiting_for_phone)


@router.message(RegistrationStates.waiting_for_phone, F.contact)
async def process_contact(message: Message, state: FSMContext):
    """Обработка контакта (номера телефона)"""
    phone = message.contact.phone_number
    if not phone.startswith("+"):
        phone = "+" + phone
    await complete_registration(message, state, phone)


@router.message(RegistrationStates.waiting_for_phone, F.text == "✍️ Ввести вручную")
async def request_manual_phone(message: Message):
    """Запрос ручного ввода номера телефона"""
    await message.answer(
        "Введите ваш номер телефона в формате:\n"
        "+7XXXXXXXXXX или 8XXXXXXXXXX\n\n"
        "Например: +79123456789"
    )


@router.message(RegistrationStates.waiting_for_phone, F.text)
async def process_manual_phone(message: Message, state: FSMContext):
    """Обработка ручного ввода номера телефона"""
    phone = message.text.strip()

    if not validate_phone(phone):
        await message.answer(
            "Неверный формат номера телефона! ❌\n\n"
            "Введите номер в формате:\n"
            "+7XXXXXXXXXX или 8XXXXXXXXXX\n\n"
            "Например: +79123456789"
        )
        return

    phone = normalize_phone(phone)
    await complete_registration(message, state, phone)


# --- Регистрация - завершение ---
async def complete_registration(message: Message, state: FSMContext, phone: str):
    """Завершение регистрации"""
    data = await state.get_data()
    name = data.get("name")

    try:
        client = await database.create_client(
            telegram_id=message.from_user.id,
            name=name,
            phone=phone
        )

        is_admin = message.from_user.id in ADMIN_IDS

        await message.answer(
            f"Отлично! Регистрация завершена! ✅\n\n"
            f"👤 Имя: {name}\n"
            f"📱 Телефон: {phone}\n\n"
            "Теперь вы можете пользоваться всеми возможностями бота.\n"
            "Выберите действие из меню:",
            reply_markup=get_main_menu(is_admin=is_admin)
        )

        await state.clear()

    except Exception as e:
        await message.answer(
            "Произошла ошибка при регистрации. Попробуйте позже или обратитесь к администратору.",
            reply_markup=get_menu_toggle_keyboard()
        )
        await state.clear()


# --- Валидация и нормализация телефона ---
def validate_phone(phone: str) -> bool:
    """Валидация номера телефона"""
    clean_phone = re.sub(r'[^\d+]', '', phone)
    patterns = [
        r'^\+7\d{10}$',
        r'^8\d{10}$',
        r'^7\d{10}$',
    ]
    return any(re.match(p, clean_phone) for p in patterns)


def normalize_phone(phone: str) -> str:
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


# --- Главное меню ---
@router.message(F.text == "📋 Меню")
async def show_menu(message: Message):
    """Показать главное меню"""
    client = await database.get_client_by_telegram_id(message.from_user.id)

    if not client:
        await message.answer(
            "Вы не зарегистрированы. Отправьте /start для регистрации.",
            reply_markup=get_menu_toggle_keyboard()
        )
        return

    is_admin = message.from_user.id in ADMIN_IDS

    await message.answer(
        "Главное меню:",
        reply_markup=get_main_menu(is_admin=is_admin)
    )


# --- Админ-панель ---
@router.message(F.text == "🔑 Админ-панель")
async def admin_panel_entry(message: Message):
    """Вход в админ-панель"""
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("У вас нет прав доступа к админ-панели.")
        return

    await message.answer(
        "Добро пожаловать в админ-панель!",
        reply_markup=get_admin_menu()
    )
