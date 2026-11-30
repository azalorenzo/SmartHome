from .analizador_semantico import validate
from .codigo_intermedio import compile_program
from .tabla_simbolos import TablaSimbolos, tabla_inicial

__all__ = ["TablaSimbolos", "compile_program", "tabla_inicial", "validate"]
