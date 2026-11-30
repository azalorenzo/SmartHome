
import unittest

from backend.runtime.executor import execute
from backend.runtime.services import MemoryServices


class TestExecutor(unittest.TestCase):

    def setUp(self):
        self.services = MemoryServices()

    def test_encender_dispositivo(self):
        ir = [
            {"op": "SET_STATE", "device": "luz_sala", "state": "ENCENDIDO"}
        ]

        execute(ir, self.services)

        self.assertEqual(
            self.services.get_state("luz_sala"),
            "ENCENDIDO"
        )

    def test_condicion_verdadera(self):
        ir = [
            {"op": "COMPARE_STATE", "device": "luz_sala", "state": "APAGADO"},
            {"op": "JUMP_IF_FALSE", "label": "fin"},
            {"op": "SET_STATE", "device": "luz_sala", "state": "ENCENDIDO"},
            {"op": "LABEL", "label": "fin"}
        ]

        execute(ir, self.services)

        self.assertEqual(
            self.services.get_state("luz_sala"),
            "ENCENDIDO"
        )

    def test_condicion_falsa(self):
        ir = [
            {"op": "COMPARE_STATE", "device": "luz_sala", "state": "ENCENDIDO"},
            {"op": "JUMP_IF_FALSE", "label": "fin"},
            {"op": "SET_STATE", "device": "luz_sala", "state": "ENCENDIDO"},
            {"op": "LABEL", "label": "fin"}
        ]

        execute(ir, self.services)

        self.assertEqual(
            self.services.get_state("luz_sala"),
            "APAGADO"
        )

    def test_notificacion(self):
        ir = [
            {"op": "NOTIFY", "message": "Prueba SmartHome"}
        ]

        execute(ir, self.services)

        self.assertEqual(len(self.services.notifications), 1)

    def test_listar_dispositivos(self):
        ir = [
            {"op": "LIST_DEVICES"}
        ]

        resultado = execute(ir, self.services)

        self.assertTrue(len(resultado) > 0)

    def test_halt(self):
        ir = [
            {"op": "HALT"},
            {"op": "SET_STATE", "device": "luz_sala", "state": "ENCENDIDO"}
        ]

        execute(ir, self.services)

        self.assertEqual(
            self.services.get_state("luz_sala"),
            "APAGADO"
        )


if __name__ == "__main__":
    unittest.main()
