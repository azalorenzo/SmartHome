
"""Servicios en memoria y comunicación SMTP para SmartHome."""

import os
import smtplib
from email.message import EmailMessage

from backend.compiler.tabla_simbolos import tabla_inicial


class MemoryServices:
    """Administra dispositivos, notificaciones y correos de prueba."""

    def __init__(self):
        self.devices = {
            simbolo.identificador: {
                "id": simbolo.identificador,
                "label": simbolo.etiqueta,
                "type": simbolo.tipo.value,
                "state": simbolo.estado.value,
            }
            for simbolo in tabla_inicial()
        }

        self.notifications = []
        self.emails = []

        self.smtp_host = os.getenv("SMTP_HOST", "localhost")
        self.smtp_port = int(os.getenv("SMTP_PORT", "1025"))
        self.smtp_sender = os.getenv(
            "SMTP_SENDER", "smarthome@localhost"
        )

    def set_state(self, device_id, state):
        """Cambia el estado de un dispositivo."""
        if device_id not in self.devices:
            raise ValueError(f"Dispositivo inexistente: {device_id}")

        self.devices[device_id]["state"] = state
        return self.devices[device_id].copy()

    def get_state(self, device_id):
        """Consulta el estado actual de un dispositivo."""
        if device_id not in self.devices:
            raise ValueError(f"Dispositivo inexistente: {device_id}")

        return self.devices[device_id]["state"]

    def list_devices(self):
        """Devuelve todos los dispositivos registrados."""
        return [
            device.copy()
            for device in self.devices.values()
        ]

    def notify(self, message):
        """Registra una notificación."""
        notification = {"message": message}
        self.notifications.append(notification)
        return notification.copy()

    def send_email(self, recipient, message):
        """Envía un correo de prueba mediante el servidor SMTP."""

        email = EmailMessage()
        email["Subject"] = "Notificación SmartHome"
        email["From"] = self.smtp_sender
        email["To"] = recipient
        email.set_content(message)

        try:
            with smtplib.SMTP(
                self.smtp_host,
                self.smtp_port,
                timeout=5
            ) as smtp:
                smtp.send_message(email)

        except (OSError, smtplib.SMTPException) as error:
            raise RuntimeError(
                f"No se pudo enviar el correo a {recipient}: {error}"
            ) from error

        result = {
            "recipient": recipient,
            "message": message,
            "subject": "Notificación SmartHome",
            "status": "sent",
        }

        self.emails.append(result)
        return result.copy()
