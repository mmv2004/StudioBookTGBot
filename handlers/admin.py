# --- Импорты ---
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

import database
from keyboards import (
    get_admin_menu,
    get_admin_services_keyboard,
    get_admin_service_edit_keyboard,
    format_bookings_page,
)
from config import ADMIN_IDS
from utils import AdminStates


# --- Инициализация роутера ---
router = Router()


# --- Главная админ-панель ---
@router.callback_query(F.data == "back_to_admin")
@router.message(F.text == "🔑 Админ-панель")
async def admin_menu(message: Message | CallbackQuery, state: FSMContext):
    user_id = message.from_user.id

    if user_id not in ADMIN_IDS:
        await message.answer("У вас нет прав доступа к админ-панели.")
        return

    if isinstance(message, CallbackQuery):
        message = message.message

    await state.clear()
    await message.answer(
        "Добро пожаловать в админ-панель!",
        reply_markup=get_admin_menu()
    )


# --- Просмотр всех записей ---
@router.callback_query(F.data == "admin_all_bookings")
async def show_all_bookings(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У вас нет прав доступа.")
        return

    raw_bookings = await database.get_all_bookings()
    if not raw_bookings:
        await callback.message.answer("На данный момент нет активных записей.")
        await callback.answer()
        return

    bookings = []
    for b in raw_bookings:
        client = await database.get_client_by_id(b.client_id)
        service = await database.get_service_by_id(b.service_id)
        b.client = client
        b.service = service
        bookings.append(b)

    await state.update_data(all_bookings=bookings)
    text, markup = format_bookings_page(bookings, page=0)
    await callback.message.answer(text, reply_markup=markup)
    await callback.answer()


# --- Пагинация записей ---
@router.callback_query(F.data.startswith("admin_page_"))
async def paginate_bookings(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    bookings = data.get("all_bookings", [])
    if not bookings:
        await callback.answer("Нет данных для отображения.")
        return

    page = int(callback.data.split("_")[-1])
    text, markup = format_bookings_page(bookings, page=page)
    await callback.message.edit_text(text, reply_markup=markup)
    await callback.answer()


# --- Управление услугами: главное меню ---
@router.callback_query(F.data == "admin_manage_services")
async def manage_services(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У вас нет прав доступа.")
        return

    services = await database.get_all_services()
    await callback.message.answer(
        "Выберите действие для управления услугами:",
        reply_markup=get_admin_services_keyboard(services)
    )
    await callback.answer()


# --- Добавление новой услуги ---
@router.callback_query(F.data == "admin_add_service")
async def add_service_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У вас нет прав доступа.")
        return

    await callback.message.answer("Введите название новой услуги:")
    await state.set_state(AdminStates.waiting_for_service_name)
    await callback.answer()


@router.message(AdminStates.waiting_for_service_name)
async def add_service_name(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("У вас нет прав доступа.")
        return

    await state.update_data(new_service_name=message.text)
    await message.answer("Введите описание услуги:")
    await state.set_state(AdminStates.waiting_for_service_description)


@router.message(AdminStates.waiting_for_service_description)
async def add_service_description(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("У вас нет прав доступа.")
        return

    await state.update_data(new_service_description=message.text)
    await message.answer("Введите цену услуги (число, например, 1500):")
    await state.set_state(AdminStates.waiting_for_service_price)


@router.message(AdminStates.waiting_for_service_price)
async def add_service_price(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("У вас нет прав доступа.")
        return

    try:
        price = float(message.text)
        if price <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Некорректная цена. Введите число больше нуля.")
        return

    data = await state.get_data()
    name = data.get("new_service_name")
    description = data.get("new_service_description")

    await database.add_service(name=name, description=description, price=price)
    await message.answer(f"Услуга \"{name}\" успешно добавлена!")
    await state.clear()

    services = await database.get_all_services()
    await message.answer(
        "Выберите действие для управления услугами:",
        reply_markup=get_admin_services_keyboard(services)
    )


# --- Редактирование услуги ---
@router.callback_query(F.data.startswith("admin_edit_service_"))
async def edit_service_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У вас нет прав доступа.")
        return

    service_id = int(callback.data.split("_")[-1])
    service = await database.get_service_by_id(service_id)
    if not service:
        await callback.message.answer("Услуга не найдена.")
        await callback.answer()
        return

    await state.update_data(editing_service_id=service_id)
    await callback.message.answer(
        f"Что вы хотите изменить в услуге \"{service.name}\"?",
        reply_markup=get_admin_service_edit_keyboard(service_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_edit_name_"))
async def edit_service_name_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У вас нет прав доступа.")
        return

    service_id = int(callback.data.split("_")[-1])
    await state.update_data(editing_service_id=service_id, editing_field="name")
    await callback.message.answer("Введите новое название услуги:")
    await state.set_state(AdminStates.waiting_for_edit_value)
    await callback.answer()


@router.callback_query(F.data.startswith("admin_edit_desc_"))
async def edit_service_desc_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У вас нет прав доступа.")
        return

    service_id = int(callback.data.split("_")[-1])
    await state.update_data(editing_service_id=service_id, editing_field="description")
    await callback.message.answer("Введите новое описание услуги:")
    await state.set_state(AdminStates.waiting_for_edit_value)
    await callback.answer()


@router.callback_query(F.data.startswith("admin_edit_price_"))
async def edit_service_price_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У вас нет прав доступа.")
        return

    service_id = int(callback.data.split("_")[-1])
    await state.update_data(editing_service_id=service_id, editing_field="price")
    await callback.message.answer("Введите новую цену услуги (число, например, 2000):")
    await state.set_state(AdminStates.waiting_for_edit_value)
    await callback.answer()


@router.message(AdminStates.waiting_for_edit_value)
async def process_edit_value(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("У вас нет прав доступа.")
        return

    data = await state.get_data()
    service_id = data.get("editing_service_id")
    field = data.get("editing_field")
    value = message.text

    if field == "price":
        try:
            value = float(value)
            if value <= 0:
                raise ValueError
        except ValueError:
            await message.answer("Некорректное значение для цены. Введите число больше нуля.")
            return

    await database.update_service(service_id, **{field: value})
    service = await database.get_service_by_id(service_id)
    await message.answer(f"Услуга \"{service.name}\" успешно обновлена! Новое значение для {field}: {value}")
    await state.clear()

    services = await database.get_all_services()
    await message.answer(
        "Выберите действие для управления услугами:",
        reply_markup=get_admin_services_keyboard(services)
    )


# --- Удаление услуги ---
@router.callback_query(F.data.startswith("admin_delete_service_"))
async def delete_service(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У вас нет прав доступа.")
        return

    service_id = int(callback.data.split("_")[-1])
    service = await database.get_service_by_id(service_id)

    if not service:
        await callback.message.answer("Услуга не найдена.")
        await callback.answer()
        return

    await database.delete_service(service_id)
    await callback.message.answer(f"Услуга \"{service.name}\" успешно удалена.")

    services = await database.get_all_services()
    await callback.message.answer(
        "Выберите действие для управления услугами:",
        reply_markup=get_admin_services_keyboard(services)
    )
    await callback.answer()


# --- Рассылка клиентам ---
@router.callback_query(F.data == "admin_newsletter")
async def newsletter_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У вас нет прав доступа.")
        return

    await callback.message.answer("Отправьте сообщение для рассылки (текст, фото, видео, документ и т.д.):")
    await state.set_state(AdminStates.waiting_for_newsletter_content)
    await callback.answer()


@router.message(AdminStates.waiting_for_newsletter_content)
async def process_newsletter_content(message: Message, state: FSMContext, bot: Bot):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("У вас нет прав доступа.")
        return

    clients = await database.get_all_clients()
    sent_count = 0

    for client in clients:
        try:
            if message.text:
                await bot.send_message(client.telegram_id, message.text)

            elif message.photo:
                await bot.send_photo(client.telegram_id, message.photo[-1].file_id, caption=message.caption)

            elif message.document:
                await bot.send_document(client.telegram_id, message.document.file_id, caption=message.caption)

            elif message.video:
                await bot.send_video(client.telegram_id, message.video.file_id, caption=message.caption)

            elif message.audio:
                await bot.send_audio(client.telegram_id, message.audio.file_id, caption=message.caption)

            elif message.voice:
                await bot.send_voice(client.telegram_id, message.voice.file_id)

            elif message.sticker:
                await bot.send_sticker(client.telegram_id, message.sticker.file_id)

            elif message.location:
                await bot.send_location(client.telegram_id,
                                        latitude=message.location.latitude,
                                        longitude=message.location.longitude)

            else:
                await bot.send_message(client.telegram_id, "❗ Тип сообщения не поддерживается.")

            sent_count += 1

        except Exception as e:
            print(f"Не удалось отправить сообщение клиенту {client.telegram_id}: {e}")

    await message.answer(f"Рассылка завершена. Отправлено {sent_count} сообщений.")
    await state.clear()

