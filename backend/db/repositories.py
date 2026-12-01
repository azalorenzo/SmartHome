
"""Operaciones de almacenamiento de SmartHome."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db.models import Device, History, Notification


def save_device(
    db: Session,
    name: str,
    device_type: str,
    state: str,
):
    device = db.scalar(
        select(Device).where(Device.name == name)
    )

    if device is None:
        device = Device(
            name=name,
            device_type=device_type,
            state=state,
        )
        db.add(device)
    else:
        device.state = state

    db.commit()
    db.refresh(device)
    return device


def get_devices(db: Session):
    return list(db.scalars(select(Device)).all())


def get_device(db: Session, device_id: int):
    return db.get(Device, device_id)


def save_history(
    db: Session,
    device_id: int,
    operation: str,
    previous_state: str | None = None,
    new_state: str | None = None,
):
    history = History(
        device_id=device_id,
        operation=operation,
        previous_state=previous_state,
        new_state=new_state,
    )

    db.add(history)
    db.commit()
    db.refresh(history)
    return history


def get_history(db: Session, limit: int = 100):
    statement = (
        select(History)
        .order_by(History.created_at.desc())
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def save_notification(db: Session, message: str):
    notification = Notification(message=message)

    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


def get_notifications(db: Session, limit: int = 100):
    statement = (
        select(Notification)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
    )
    return list(db.scalars(statement).all())
