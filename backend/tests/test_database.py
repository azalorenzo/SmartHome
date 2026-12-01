
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.db.models import Base
from backend.db import repositories


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(bind=engine)

    session = TestingSession()

    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_guardar_dispositivo(db):
    device = repositories.save_device(
        db,
        "luz_sala",
        "LUZ",
        "ENCENDIDO",
    )

    assert device.name == "luz_sala"
    assert device.state == "ENCENDIDO"


def test_actualizar_estado_dispositivo(db):
    repositories.save_device(db, "luz_sala", "LUZ", "APAGADO")

    device = repositories.save_device(
        db,
        "luz_sala",
        "LUZ",
        "ENCENDIDO",
    )

    assert device.state == "ENCENDIDO"
    assert len(repositories.get_devices(db)) == 1


def test_guardar_historial(db):
    device = repositories.save_device(
        db,
        "luz_sala",
        "LUZ",
        "APAGADO",
    )

    history = repositories.save_history(
        db,
        device.id,
        "ENCENDER",
        "APAGADO",
        "ENCENDIDO",
    )

    assert history.operation == "ENCENDER"
    assert history.previous_state == "APAGADO"
    assert history.new_state == "ENCENDIDO"


def test_guardar_notificacion(db):
    notification = repositories.save_notification(
        db,
        "La luz de la sala fue encendida",
    )

    notifications = repositories.get_notifications(db)

    assert notification.message == "La luz de la sala fue encendida"
    assert len(notifications) == 1
