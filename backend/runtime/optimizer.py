
"""Optimizador de instrucciones intermedias de SmartHome."""

from collections.abc import Mapping


def _obtener(instruccion, *campos):
    """Obtiene un campo de una instrucción."""
    if isinstance(instruccion, Mapping):
        for campo in campos:
            if campo in instruccion:
                return instruccion[campo]
    else:
        for campo in campos:
            if hasattr(instruccion, campo):
                return getattr(instruccion, campo)

    return None


def _operacion(instruccion):
    """Obtiene el nombre de la operación."""
    valor = _obtener(
        instruccion,
        "op",
        "opcode",
        "operation",
        "operacion"
    )

    if valor is None:
        return ""

    return str(getattr(valor, "name", valor)).upper()


def optimize(ir):
    """
    Elimina escrituras redundantes y sobrescritas.

    Solo optimiza bloques consecutivos de SET_STATE.
    Las demás instrucciones separan los bloques.
    """

    instrucciones = list(ir)
    resultado = []
    bloque = []

    def optimizar_bloque():
        if not bloque:
            return

        ultima_escritura = {}

        # Guardamos la última escritura de cada dispositivo.
        for indice, instruccion in enumerate(bloque):
            dispositivo = _obtener(
                instruccion,
                "device",
                "device_id",
                "dispositivo"
            )

            ultima_escritura[dispositivo] = indice

        # Conservamos las últimas escrituras en su orden original.
        for indice, instruccion in enumerate(bloque):
            dispositivo = _obtener(
                instruccion,
                "device",
                "device_id",
                "dispositivo"
            )

            if ultima_escritura[dispositivo] == indice:
                resultado.append(instruccion)

        bloque.clear()

    for instruccion in instrucciones:
        if _operacion(instruccion) == "SET_STATE":
            bloque.append(instruccion)
        else:
            optimizar_bloque()
            resultado.append(instruccion)

    # Procesamos el último bloque.
    optimizar_bloque()

    return resultado
