
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.api.main import app
from backend.db.models import Base
from backend.db.session import get_db


engine_test = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    bind=engine_test,
    autoflush=False,
    autocommit=False,
)

Base.metadata.create_all(bind=engine_test)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def setup_function():
    Base.metadata.drop_all(bind=engine_test)
    Base.metadata.create_all(bind=engine_test)


def teardown_module():
    app.dependency_overrides.clear()
    engine_test.dispose()


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_crear_dispositivo():
    response = client.post(
        "/api/devices",
        json={
            "name": "luz_sala",
            "device_type": "LUZ",
            "state": "APAGADO",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "luz_sala"


def test_consultar_dispositivos():
    client.post(
        "/api/devices",
        json={
            "name": "luz_sala",
            "device_type": "LUZ",
            "state": "APAGADO",
        },
    )

    response = client.get("/api/devices")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_actualizar_estado():
    created = client.post(
        "/api/devices",
        json={
            "name": "luz_sala",
            "device_type": "LUZ",
            "state": "APAGADO",
        },
    )

    device_id = created.json()["id"]

    response = client.patch(
        f"/api/devices/{device_id}/state",
        json={"state": "ENCENDIDO"},
    )

    assert response.status_code == 200
    assert response.json()["state"] == "ENCENDIDO"


def test_crear_notificacion():
    response = client.post(
        "/api/notifications",
        json={"message": "Luz encendida"},
    )

    assert response.status_code == 201
    assert response.json()["message"] == "Luz encendida"


def test_consultar_historial():
    created = client.post(
        "/api/devices",
        json={
            "name": "luz_sala",
            "device_type": "LUZ",
            "state": "APAGADO",
        },
    )

    device_id = created.json()["id"]

    client.patch(
        f"/api/devices/{device_id}/state",
        json={"state": "ENCENDIDO"},
    )

    response = client.get("/api/history")

    assert response.status_code == 200
    assert len(response.json()) == 1
