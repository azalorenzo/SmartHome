"""Registra ejecuciones y carga el catálogo inicial."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0002_executions"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

ESTADOS_VALIDOS = """
(device_type IN ('LUZ', 'VENTILADOR') AND state IN ('ENCENDIDO', 'APAGADO'))
OR (device_type = 'PUERTA' AND state IN ('ABIERTA', 'CERRADA'))
OR (device_type = 'ALARMA' AND state IN ('ACTIVADA', 'DESACTIVADA'))
"""


def upgrade():
    op.add_column("devices", sa.Column("label", sa.String(100)))
    op.create_check_constraint("ck_devices_tipo_estado", "devices", ESTADOS_VALIDOS)
    op.create_table(
        "executions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("source", sa.Text, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("diagnostics", JSONB, nullable=False),
        sa.Column("results", JSONB, nullable=False),
        sa.Column("final_states", JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    op.add_column("notifications", sa.Column("execution_id", sa.Integer))
    op.create_foreign_key(
        "fk_notifications_execution", "notifications", "executions", ["execution_id"], ["id"]
    )
    op.execute("""
        INSERT INTO devices (name, label, device_type, state, updated_at) VALUES
        ('luz_sala', 'Luz de la sala', 'LUZ', 'APAGADO', CURRENT_TIMESTAMP),
        ('ventilador1', 'Ventilador', 'VENTILADOR', 'APAGADO', CURRENT_TIMESTAMP),
        ('puerta_principal', 'Puerta principal', 'PUERTA', 'CERRADA', CURRENT_TIMESTAMP),
        ('alarma1', 'Alarma', 'ALARMA', 'DESACTIVADA', CURRENT_TIMESTAMP)
        ON CONFLICT (name) DO UPDATE SET label = EXCLUDED.label
    """)


def downgrade():
    op.drop_constraint("fk_notifications_execution", "notifications", type_="foreignkey")
    op.drop_column("notifications", "execution_id")
    op.drop_table("executions")
    op.drop_constraint("ck_devices_tipo_estado", "devices", type_="check")
    op.drop_column("devices", "label")
