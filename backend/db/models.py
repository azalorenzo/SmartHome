
"""Modelos de base de datos de SmartHome."""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Clase base para los modelos."""
    pass


class Device(Base):
    """Almacena los dispositivos y sus estados actuales."""

    __tablename__ = "devices"
    __table_args__ = (
        CheckConstraint(
            "(device_type IN ('LUZ', 'VENTILADOR') AND state IN ('ENCENDIDO', 'APAGADO')) "
            "OR (device_type = 'PUERTA' AND state IN ('ABIERTA', 'CERRADA')) "
            "OR (device_type = 'ALARMA' AND state IN ('ACTIVADA', 'DESACTIVADA'))",
            name="ck_devices_tipo_estado",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    device_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    label: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class History(Base):
    """Registra las operaciones realizadas en los dispositivos."""

    __tablename__ = "history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id"), nullable=False
    )
    operation: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    previous_state: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    new_state: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class Notification(Base):
    """Almacena las notificaciones del sistema."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    execution_id: Mapped[int | None] = mapped_column(ForeignKey("executions.id"))
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class Execution(Base):
    __tablename__ = "executions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16))
    diagnostics: Mapped[list] = mapped_column(JSON().with_variant(JSONB(), "postgresql"))
    results: Mapped[list] = mapped_column(JSON().with_variant(JSONB(), "postgresql"))
    final_states: Mapped[list] = mapped_column(JSON().with_variant(JSONB(), "postgresql"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
