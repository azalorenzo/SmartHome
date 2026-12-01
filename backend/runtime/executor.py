
"""Máquina virtual para ejecutar el código intermedio de SmartHome."""

from collections.abc import Mapping


class ExecutionError(Exception):
    """Error producido durante la ejecución de instrucciones."""

    def __init__(self, mensaje, linea=1, columna=1, resultados=None):
        super().__init__(mensaje)
        self.linea = linea
        self.columna = columna
        self.resultados = [] if resultados is None else resultados


def _get(instruction, *names, default=None):
    """Obtiene un campo de una instrucción u objeto."""
    for name in names:
        if isinstance(instruction, Mapping):
            if name in instruction:
                return instruction[name]
        elif hasattr(instruction, name):
            return getattr(instruction, name)

    return default


def _value(value):
    """Convierte enumeraciones a valores de texto."""
    return value.value if hasattr(value, "value") else value


def _opcode(instruction):
    """Obtiene el nombre de la operación."""
    operation = _get(
        instruction,
        "op",
        "opcode",
        "operation",
        "operacion"
    )

    if operation is None:
        raise ExecutionError(
            "Instrucción sin operación definida."
        )

    return str(_value(operation)).upper()


def _field(instruction, *names):
    """Obtiene un campo obligatorio."""
    value = _get(instruction, *names)

    if value is None:
        raise ExecutionError(
            f"Falta un campo obligatorio: {', '.join(names)}."
        )

    return _value(value)


def execute(ir, services):
    """
    Ejecuta instrucciones de código intermedio.

    Recibe una lista de instrucciones y los servicios
    encargados de administrar los dispositivos.
    """

    instructions = list(ir)
    results = []
    confirmar = getattr(services, "confirmar_estados", None)

    # Primera pasada: localizar únicamente las etiquetas.
    labels = {}

    for index, instruction in enumerate(instructions):
        if _opcode(instruction) == "LABEL":
            label = _get(
                instruction,
                "name",
                "label",
                "etiqueta"
            )

            if label is None:
                raise ExecutionError(
                    "Etiqueta sin nombre."
                )

            label = str(_value(label))

            if label in labels:
                raise ExecutionError(
                    f"Etiqueta duplicada: {label}."
                )

            labels[label] = index

    # Segunda pasada: ejecutar las instrucciones.
    pc = 0
    condition = False

    while pc < len(instructions):
        instruction = instructions[pc]
        operation = _opcode(instruction)

        line = _get(
            instruction,
            "line",
            "linea",
            default=0
        )

        try:
            if confirmar is not None and operation != "SET_STATE":
                confirmar()

            if operation == "SET_STATE":
                device = _field(
                    instruction,
                    "device",
                    "device_id",
                    "dispositivo"
                )

                state = _field(
                    instruction,
                    "state",
                    "estado"
                )

                data = services.set_state(device, state)

                if confirmar is None:
                    results.append({"line": line, "kind": "SET_STATE", "data": data})

            elif operation == "GET_STATE":
                device = _field(
                    instruction,
                    "device",
                    "device_id",
                    "dispositivo"
                )

                state = services.get_state(device)

                results.append({
                    "line": line,
                    "kind": "GET_STATE",
                    "data": {
                        "device": device,
                        "state": state
                    }
                })

            elif operation == "LIST_DEVICES":
                devices = services.list_devices()

                results.append({
                    "line": line,
                    "kind": "LIST_DEVICES",
                    "data": devices
                })

            elif operation == "COMPARE_STATE":
                device = _field(
                    instruction,
                    "device",
                    "device_id",
                    "dispositivo"
                )

                expected = _field(
                    instruction,
                    "state",
                    "estado"
                )

                actual = services.get_state(device)
                condition = actual == expected

                results.append({
                    "line": line,
                    "kind": "COMPARE_STATE",
                    "data": {
                        "device": device,
                        "expected": expected,
                        "actual": actual,
                        "matches": condition
                    }
                })

            elif operation == "JUMP_IF_FALSE":
                if not condition:
                    target = str(_field(
                        instruction,
                        "target",
                        "label",
                        "etiqueta",
                        "destino"
                    ))

                    if target not in labels:
                        raise ExecutionError(
                            f"Etiqueta inexistente: {target}."
                        )

                    pc = labels[target]
                    continue

            elif operation == "NOTIFY":
                message = _field(
                    instruction,
                    "message",
                    "mensaje"
                )

                notification = services.notify(message)

                results.append({
                    "line": line,
                    "kind": "NOTIFY",
                    "data": notification
                })

            elif operation == "SEND_EMAIL":
                recipient = _field(
                    instruction,
                    "recipient",
                    "destinatario"
                )

                message = _field(
                    instruction,
                    "message",
                    "mensaje"
                )

                email = services.send_email(
                    recipient,
                    message
                )

                results.append({
                    "line": line,
                    "kind": "SEND_EMAIL",
                    "data": email
                })

            elif operation == "LABEL":
                pass

            elif operation == "HALT":
                break

            else:
                raise ExecutionError(
                    f"Operación desconocida: {operation}."
                )

        except Exception as error:

            raise ExecutionError(
                f"Error ejecutando {operation} "
                f"en la línea {line}: {error}",
                line or 1, _get(instruction, "column", default=1), results,
            ) from error

        pc += 1

    return results
