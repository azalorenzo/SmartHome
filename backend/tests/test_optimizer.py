
import unittest

from backend.runtime.optimizer import optimize


class TestOptimizer(unittest.TestCase):

    def test_eliminar_escrituras_repetidas(self):
        ir = [
            {"op": "SET_STATE", "device": "luz_sala", "state": "ENCENDIDO"},
            {"op": "SET_STATE", "device": "luz_sala", "state": "ENCENDIDO"}
        ]

        resultado = optimize(ir)

        self.assertEqual(len(resultado), 1)

    def test_conservar_ultima_escritura(self):
        ir = [
            {"op": "SET_STATE", "device": "luz_sala", "state": "ENCENDIDO"},
            {"op": "SET_STATE", "device": "luz_sala", "state": "APAGADO"}
        ]

        resultado = optimize(ir)

        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0]["state"], "APAGADO")

    def test_no_eliminar_consultas(self):
        ir = [
            {"op": "SET_STATE", "device": "luz_sala", "state": "ENCENDIDO"},
            {"op": "GET_STATE", "device": "luz_sala"},
            {"op": "SET_STATE", "device": "luz_sala", "state": "APAGADO"}
        ]

        resultado = optimize(ir)

        self.assertEqual(len(resultado), 3)

    def test_no_eliminar_notificaciones(self):
        ir = [
            {"op": "NOTIFY", "message": "Primera notificación"},
            {"op": "NOTIFY", "message": "Segunda notificación"}
        ]

        resultado = optimize(ir)

        self.assertEqual(len(resultado), 2)


if __name__ == "__main__":
    unittest.main()
