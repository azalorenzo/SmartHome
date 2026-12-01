
"""Rutas de la API de SmartHome."""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.db import repositories
from backend.db.models import Execution
from backend.compiler.tabla_simbolos import ESTADOS_POR_TIPO
from .ejecuciones import (
    ejecutar_programa, listar_dispositivos, presentar_ejecucion, serializar_lote,
)

router = APIRouter(prefix="/api", tags=["SmartHome"])


# MODELOS DE ENTRADA

class DeviceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    device_type: str = Field(min_length=1, max_length=50)
    state: str = Field(min_length=1, max_length=50)


class DeviceStateUpdate(BaseModel):
    state: str = Field(min_length=1, max_length=50)


class NotificationCreate(BaseModel):
    message: str = Field(min_length=1)


class ExecutionCreate(BaseModel):
    source: str


def validar_estado(tipo, estado):
    if estado not in ESTADOS_POR_TIPO.get(tipo, ()):
        raise HTTPException(status_code=422, detail="Tipo o estado de dispositivo inválido")


@router.post("/executions")
def run_execution(data: ExecutionCreate, db: Session = Depends(get_db)):
    resultado = ejecutar_programa(db, data.source)
    return {campo: resultado[campo] for campo in ("id", "status", "diagnostics", "results")}


@router.get("/executions")
def list_executions(db: Session = Depends(get_db)):
    consulta = select(Execution).order_by(Execution.created_at.desc(), Execution.id.desc()).limit(50)
    return [presentar_ejecucion(fila) for fila in db.scalars(consulta)]


# CONSULTAR DISPOSITIVOS

@router.get("/devices")
def list_devices(db: Session = Depends(get_db)):
    return listar_dispositivos(db)


@router.get("/devices/{device_id}")
def device_detail(
    device_id: int,
    db: Session = Depends(get_db),
):
    device = repositories.get_device(db, device_id)

    if device is None:
        raise HTTPException(
            status_code=404,
            detail="Dispositivo no encontrado",
        )

    return device


# REGISTRAR DISPOSITIVOS

@router.post("/devices", status_code=201)
def create_device(
    data: DeviceCreate,
    db: Session = Depends(get_db),
):
    validar_estado(data.device_type, data.state)
    with serializar_lote(db):
        return registrar_dispositivo(db, data)


def registrar_dispositivo(db, data):
    existing = repositories.get_devices(db)

    if any(device.name == data.name for device in existing):
        raise HTTPException(
            status_code=409,
            detail="El dispositivo ya existe",
        )

    return repositories.save_device(
        db,
        data.name,
        data.device_type,
        data.state,
    )


# ACTUALIZAR ESTADO

@router.patch("/devices/{device_id}/state")
def update_device_state(
    device_id: int,
    data: DeviceStateUpdate,
    db: Session = Depends(get_db),
):
    with serializar_lote(db):
        return cambiar_estado(db, device_id, data)


def cambiar_estado(db, device_id, data):
    device = repositories.get_device(db, device_id)

    if device is None:
        raise HTTPException(
            status_code=404,
            detail="Dispositivo no encontrado",
        )

    validar_estado(device.device_type, data.state)
    previous_state = device.state

    repositories.save_history(
        db,
        device.id,
        "CAMBIO_ESTADO",
        previous_state,
        data.state,
    )

    return repositories.save_device(
        db,
        device.name,
        device.device_type,
        data.state,
    )


# CONSULTAR HISTORIAL

@router.get("/history")
def list_history(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return repositories.get_history(db, limit)


# CONSULTAR NOTIFICACIONES

@router.get("/notifications")
def list_notifications(
    limit: int = Query(default=50, ge=1, le=50),
    db: Session = Depends(get_db),
):
    return repositories.get_notifications(db, limit)


# REGISTRAR NOTIFICACIONES

@router.post("/notifications", status_code=201)
def create_notification(
    data: NotificationCreate,
    db: Session = Depends(get_db),
):
    return repositories.save_notification(db, data.message)
