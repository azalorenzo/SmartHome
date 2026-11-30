from backend.language.arbol_sintactico import (
    Condicional, Consulta, Control, EnvioCorreo, ListadoDispositivos, Notificacion,
)
from .analizador_semantico import validate
from .tabla_simbolos import ESTADO_RESULTANTE


def compile_program(ast, symbols):
    """Devuelve instrucciones de IR o diagnósticos semánticos."""
    diagnosticos = validate(ast, symbols)
    if diagnosticos:
        return diagnosticos

    ir = []

    def emitir(op, nodo, **campos):
        ir.append({"op": op, "line": nodo.linea, "column": nodo.columna, **campos})

    for nodo in ast.instrucciones:
        simple = nodo
        if isinstance(nodo, Condicional):
            etiqueta = f"fin_{len(ir)}"
            emitir("COMPARE_STATE", nodo, device=nodo.dispositivo, state=nodo.estado.value)
            emitir("JUMP_IF_FALSE", nodo, label=etiqueta)
            simple = nodo.instruccion

        match simple:
            case Control():
                emitir("SET_STATE", simple, device=simple.dispositivo,
                       state=ESTADO_RESULTANTE[simple.operacion].value)
            case Consulta():
                emitir("GET_STATE", simple, device=simple.dispositivo)
            case ListadoDispositivos():
                emitir("LIST_DEVICES", simple)
            case Notificacion():
                emitir("NOTIFY", simple, message=simple.mensaje)
            case EnvioCorreo():
                emitir("SEND_EMAIL", simple, recipient=simple.destinatario, message=simple.mensaje)

        if isinstance(nodo, Condicional):
            emitir("LABEL", nodo, name=etiqueta)

    emitir("HALT", ast)
    return ir
