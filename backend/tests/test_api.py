
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.api.main import app
from backend.api import ejecuciones
from backend.db.models import Base
from backend.db.session import get_db
from backend.runtime.services import MemoryServices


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


def registrar_luz():
    assert client.post("/api/devices", json={
        "name": "luz_sala", "device_type": "LUZ", "state": "APAGADO",
    }).status_code == 201


def test_ejecuta_lote_y_registra_resultados():
    registrar_luz()
    fuente = (
        "ENCENDER luz_sala\nCONSULTAR luz_sala\n"
        'SI luz_sala == ENCENDIDO ENTONCES NOTIFICAR "Luz encendida"\n'
        "SI luz_sala == APAGADO ENTONCES NOTIFICAR \"No se ejecuta\"\n"
        "APAGAR luz_sala"
    )
    respuesta = client.post("/api/executions", json={"source": fuente})
    assert respuesta.status_code == 200
    ejecucion = respuesta.json()
    assert ejecucion["status"] == "succeeded"
    assert ejecucion["results"][0]["data"]["state"] == "ENCENDIDO"
    assert client.get("/api/devices").json() == [
        {"id": "luz_sala", "label": "luz_sala", "type": "LUZ", "state": "APAGADO"},
    ]
    notificaciones = client.get("/api/notifications").json()
    assert [fila["message"] for fila in notificaciones] == ["Luz encendida"]
    assert notificaciones[0]["execution_id"] == ejecucion["id"]
    assert client.get("/api/executions").json()[0]["source"] == fuente


def test_rechaza_lote_completo_sin_cambiar_estados():
    registrar_luz()
    respuesta = client.post("/api/executions", json={
        "source": "ENCENDER luz_sala\nENCENDER dispositivo99",
    }).json()
    assert respuesta["status"] == "rejected"
    assert respuesta["diagnostics"][0]["fase"] == "semantica"
    assert client.get("/api/devices").json()[0]["state"] == "APAGADO"
    assert client.get("/api/executions").json()[0]["id"] == respuesta["id"]


def test_optimizar_conserva_consultas_y_estados_finales(monkeypatch):
    registrar_luz()
    datos = {"source": (
        "ENCENDER luz_sala\nAPAGAR luz_sala\nENCENDER luz_sala\n"
        "ENCENDER luz_sala\nCONSULTAR luz_sala\nAPAGAR luz_sala"
    )}
    optimizado = client.post("/api/executions", json=datos).json()
    monkeypatch.setattr(ejecuciones, "optimize", lambda instrucciones: instrucciones)
    original = client.post("/api/executions", json=datos).json()
    assert optimizado["status"] == original["status"] == "succeeded"
    assert optimizado["results"] == original["results"] == [
        {"line": 5, "kind": "GET_STATE", "data": {"device": "luz_sala", "state": "ENCENDIDO"}},
    ]
    historial = client.get("/api/executions").json()
    assert historial[0]["final_states"] == historial[1]["final_states"]
    assert historial[0]["final_states"][0]["state"] == "APAGADO"


def test_fallo_smtp_conserva_efectos_confirmados(monkeypatch):
    registrar_luz()

    def fallar_envio(self, recipient, message):
        raise RuntimeError("SMTP no disponible")

    monkeypatch.setattr(MemoryServices, "send_email", fallar_envio)
    respuesta = client.post("/api/executions", json={
        "source": (
            'ENCENDER luz_sala\nNOTIFICAR "Confirmada"\n'
            'ENVIAR CORREO A "demo@example.com" MENSAJE "Hola"\nAPAGAR luz_sala'
        ),
    }).json()
    assert respuesta["status"] == "failed"
    assert respuesta["diagnostics"][0]["linea"] == 3
    assert [resultado["kind"] for resultado in respuesta["results"]] == ["NOTIFY"]
    assert client.get("/api/devices").json()[0]["state"] == "ENCENDIDO"
