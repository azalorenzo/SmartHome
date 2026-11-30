from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from threading import Lock

from sqlalchemy import select, text

from backend.compiler.codigo_intermedio import compile_program
from backend.compiler.tabla_simbolos import TablaSimbolos
from backend.db.models import Device, Execution, History, Notification
from backend.language import parse
from backend.language.diagnosticos import Diagnostico
from backend.runtime.executor import ExecutionError, execute
from backend.runtime.optimizer import optimize
from backend.runtime.services import MemoryServices


_cerrojo_lotes = Lock()


@contextmanager
def serializar_lote(db):
    """Mantiene el cerrojo durante todo el lote, incluso entre commits."""
    with _cerrojo_lotes:
        motor = db.get_bind()
        if motor.dialect.name != "postgresql":
            yield
            return
        with motor.connect() as conexion:
            conexion.execute(text("SELECT pg_advisory_lock(7148230)"))
            try:
                yield
            finally:
                try:
                    conexion.execute(text("SELECT pg_advisory_unlock(7148230)"))
                except Exception:
                    conexion.invalidate()
                    raise


def presentar_dispositivo(dispositivo):
    return {
        "id": dispositivo.name,
        "label": dispositivo.label or dispositivo.name,
        "type": dispositivo.device_type,
        "state": dispositivo.state,
    }


def listar_dispositivos(db):
    filas = db.scalars(select(Device).order_by(Device.name))
    return [presentar_dispositivo(fila) for fila in filas]


def presentar_ejecucion(ejecucion):
    return {
        "id": ejecucion.id,
        "source": ejecucion.source,
        "status": ejecucion.status,
        "diagnostics": ejecucion.diagnostics,
        "results": ejecucion.results,
        "final_states": ejecucion.final_states,
        "created_at": ejecucion.created_at,
        "finished_at": ejecucion.finished_at,
    }


class ServiciosPersistentes(MemoryServices):
    def __init__(self, db, ejecucion_id):
        super().__init__()
        self.db = db
        self.ejecucion_id = ejecucion_id
        self.estados_pendientes = {}

    def set_state(self, device_id, state):
        self.estados_pendientes[device_id] = state

    def confirmar_estados(self):
        if not self.estados_pendientes:
            return
        for nombre, estado in self.estados_pendientes.items():
            fila = self.db.scalar(select(Device).where(Device.name == nombre))
            anterior = fila.state
            fila.state = estado
            fila.updated_at = datetime.now(timezone.utc)
            self.db.add(History(
                device_id=fila.id, operation="CAMBIO_ESTADO",
                previous_state=anterior, new_state=estado,
            ))
        self.db.commit()
        self.estados_pendientes.clear()

    def get_state(self, device_id):
        return self.db.scalar(select(Device.state).where(Device.name == device_id))

    def list_devices(self):
        return listar_dispositivos(self.db)

    def notify(self, message):
        fila = Notification(message=message, execution_id=self.ejecucion_id)
        self.db.add(fila)
        self.db.flush()
        datos = {"id": fila.id, "message": message, "execution_id": self.ejecucion_id}
        self.db.commit()
        return datos


def ejecutar_programa(db, fuente):
    with serializar_lote(db):
        ejecucion = Execution(
            source=fuente, status="running", diagnostics=[], results=[], final_states=[],
            created_at=datetime.now(timezone.utc),
        )
        db.add(ejecucion)
        db.flush()
        identificador = ejecucion.id
        arbol = parse(fuente)
        instrucciones = arbol if isinstance(arbol, list) else compile_program(
            arbol, TablaSimbolos.desde_registros(listar_dispositivos(db))
        )
        if isinstance(instrucciones[0], Diagnostico):
            ejecucion.status = "rejected"
            ejecucion.diagnostics = [asdict(diagnostico) for diagnostico in instrucciones]
        else:
            db.commit()
            try:
                ejecucion.results = execute(
                    optimize(instrucciones), ServiciosPersistentes(db, identificador)
                )
                ejecucion.status = "succeeded"
            except ExecutionError as error:
                db.rollback()
                ejecucion.status = "failed"
                ejecucion.results = error.resultados
                ejecucion.diagnostics = [{
                    "fase": "ejecucion", "linea": error.linea,
                    "columna": error.columna, "mensaje": str(error),
                }]

        ejecucion.final_states = listar_dispositivos(db)
        ejecucion.finished_at = datetime.now(timezone.utc)
        db.commit()
        return presentar_ejecucion(ejecucion)
