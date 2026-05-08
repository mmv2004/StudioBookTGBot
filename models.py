# --- Импорты ---
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, BigInteger
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship


# --- Базовая модель ---
Base = declarative_base()


# --- Модель клиента ---
class Client(Base):
    __tablename__ = 'clients'

    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    registration_date = Column(DateTime, default=datetime.now)

    bookings = relationship(
        'Booking',
        back_populates='client',
        cascade='all, delete-orphan'
    )

    def __repr__(self):
        return f"<Client(id={self.id}, telegram_id={self.telegram_id}, name='{self.name}')>"


# --- Модель услуги ---
class Service(Base):
    __tablename__ = 'services'

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(String, nullable=False)
    price = Column(Integer, nullable=False)  # Цена в рублях, целое число

    bookings = relationship(
        'Booking',
        back_populates='service',
        cascade='all, delete-orphan'
    )

    def __repr__(self):
        return f"<Service(id={self.id}, name='{self.name}', price={self.price})>"


# --- Модель записи ---
class Booking(Base):
    __tablename__ = 'bookings'

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey('clients.id', ondelete='CASCADE'), nullable=False)
    service_id = Column(Integer, ForeignKey('services.id', ondelete='CASCADE'), nullable=False)
    datetime = Column(DateTime, nullable=False)
    status = Column(String, default='подтверждена')  # подтверждена, отменена

    client = relationship('Client', back_populates='bookings')
    service = relationship('Service', back_populates='bookings')

    def __repr__(self):
        return (
            f"<Booking(id={self.id}, client_id={self.client_id}, "
            f"service_id={self.service_id}, datetime='{self.datetime}')>"
        )


# --- Модель администратора ---
class Admin(Base):
    __tablename__ = 'admins'

    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    name = Column(String, nullable=False)
    role = Column(String, default='admin')  # admin, superadmin

    def __repr__(self):
        return (
            f"<Admin(id={self.id}, telegram_id={self.telegram_id}, "
            f"name='{self.name}', role='{self.role}')>"
        )
