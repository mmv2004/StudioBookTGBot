# --- Импорты ---
from typing import Optional, List
from enum import Enum
from datetime import date, datetime, timedelta

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, delete, update, func

from models import Base, Client, Service, Booking, Admin
from config import DATABASE_URL, WORK_START_HOUR, WORK_END_HOUR, SLOT_DURATION_MINUTES


# --- Подключение к базе данных ---
engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


# --- Статусы бронирования ---
class BookingStatus(str, Enum):
    CONFIRMED = "подтверждена"
    CANCELLED = "отменена"


# --- Инициализация базы данных ---
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# --- Утилиты ---
async def get_one(session: AsyncSession, stmt) -> Optional[object]:
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


def get_max_slots_per_day() -> int:
    """
    Вычисляет максимальное количество слотов в день
    на основе рабочих часов и длительности слота.
    """
    work_minutes = (WORK_END_HOUR - WORK_START_HOUR) * 60
    return work_minutes // SLOT_DURATION_MINUTES


# --- Методы: Клиенты ---
async def get_client_by_telegram_id(telegram_id: int) -> Optional[Client]:
    async with async_session() as session:
        return await get_one(session, select(Client).where(Client.telegram_id == telegram_id))


async def get_client_by_id(client_id: int) -> Optional[Client]:
    async with async_session() as session:
        return await get_one(session, select(Client).where(Client.id == client_id))


async def create_client(telegram_id: int, name: str, phone: str) -> Client:
    async with async_session() as session:
        client = Client(telegram_id=telegram_id, name=name, phone=phone)
        session.add(client)
        await session.commit()
        await session.refresh(client)
        return client


async def get_all_clients() -> List[Client]:
    async with async_session() as session:
        result = await session.execute(select(Client))
        return result.scalars().all()


# --- Методы: Услуги ---
async def get_all_services() -> List[Service]:
    async with async_session() as session:
        result = await session.execute(select(Service))
        return result.scalars().all()


async def get_service_by_id(service_id: int) -> Optional[Service]:
    async with async_session() as session:
        return await get_one(session, select(Service).where(Service.id == service_id))


async def add_service(name: str, description: str, price: int) -> Service:
    async with async_session() as session:
        service = Service(name=name, description=description, price=price)
        session.add(service)
        await session.commit()
        await session.refresh(service)
        return service


async def delete_service(service_id: int) -> None:
    async with async_session() as session:
        await session.execute(delete(Service).where(Service.id == service_id))
        await session.commit()


async def update_service(
    service_id: int,
    name: Optional[str] = None,
    description: Optional[str] = None,
    price: Optional[int] = None
) -> None:
    update_data = {}
    if name:
        update_data["name"] = name
    if description:
        update_data["description"] = description
    if price is not None:
        update_data["price"] = price

    if update_data:
        async with async_session() as session:
            await session.execute(
                update(Service).where(Service.id == service_id).values(**update_data)
            )
            await session.commit()


# --- Методы: Бронирования ---
async def create_booking(client_id: int, service_id: int, datetime_obj: datetime) -> Booking:
    async with async_session() as session:
        booking = Booking(client_id=client_id, service_id=service_id, datetime=datetime_obj)
        session.add(booking)
        await session.commit()
        await session.refresh(booking)
        return booking


async def get_client_bookings(client_id: int) -> List[Booking]:
    async with async_session() as session:
        result = await session.execute(
            select(Booking).where(
                Booking.client_id == client_id,
                Booking.status == BookingStatus.CONFIRMED
            )
        )
        return result.scalars().all()


async def get_booking_by_id(booking_id: int) -> Optional[Booking]:
    async with async_session() as session:
        return await get_one(session, select(Booking).where(Booking.id == booking_id))


async def cancel_booking(booking_id: int) -> None:
    async with async_session() as session:
        await session.execute(
            update(Booking)
            .where(Booking.id == booking_id)
            .values(status=BookingStatus.CANCELLED)
        )
        await session.commit()


async def check_time_availability(datetime_obj: datetime) -> bool:
    async with async_session() as session:
        result = await session.execute(
            select(Booking).where(
                Booking.datetime == datetime_obj,
                Booking.status == BookingStatus.CONFIRMED
            )
        )
        return result.scalar_one_or_none() is None


async def get_all_bookings() -> List[Booking]:
    async with async_session() as session:
        result = await session.execute(select(Booking))
        return result.scalars().all()


async def get_occupied_dates(start_date: date, end_date: date) -> List[date]:
    """
    Возвращает даты, в которые количество записей достигло лимита.
    """
    max_slots = get_max_slots_per_day()
    async with async_session() as session:
        result = await session.execute(
            select(func.date(Booking.datetime))
            .where(
                Booking.datetime >= start_date,
                Booking.datetime <= end_date,
                Booking.status == BookingStatus.CONFIRMED
            )
            .group_by(func.date(Booking.datetime))
            .having(func.count() >= max_slots)
        )
        return [row[0] for row in result.fetchall()]


async def get_occupied_times(target_date: date) -> List[datetime]:
    """
    Возвращает список datetime, занятых на указанную дату.
    """
    async with async_session() as session:
        result = await session.execute(
            select(Booking.datetime).where(
                func.date(Booking.datetime) == target_date,
                Booking.status == BookingStatus.CONFIRMED
            )
        )
        return [row[0] for row in result.fetchall()]


# --- Методы: Администраторы ---
async def is_admin(telegram_id: int) -> bool:
    async with async_session() as session:
        admin = await get_one(session, select(Admin).where(Admin.telegram_id == telegram_id))
        return admin is not None


async def add_admin(telegram_id: int, name: str, role: str = "admin") -> Admin:
    async with async_session() as session:
        admin = Admin(telegram_id=telegram_id, name=name, role=role)
        session.add(admin)
        await session.commit()
        await session.refresh(admin)
        return admin


# --- Закрытие соединения ---
async def close_db():
    await engine.dispose()
