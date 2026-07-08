"""
ast_nodes.py — Definición de los nodos del Árbol de Sintaxis Abstracta (AST)
de UnitCalc.

Cada nodo guarda línea y columna del token que lo originó, para que el
analizador semántico pueda reportar errores posicionales precisos.
"""

from dataclasses import dataclass, field


@dataclass
class Nodo:
    linea: int
    columna: int


# --------------------------------------------------------------------------
# Programa y sentencias
# --------------------------------------------------------------------------

@dataclass
class Programa(Nodo):
    sentencias: list = field(default_factory=list)


@dataclass
class Declaracion(Nodo):
    nombre: str
    tipo: str                # "longitud" | "masa" | "tiempo"
    inicializador: object     # nodo de expresión, o None si no se inicializa


@dataclass
class Asignacion(Nodo):
    nombre: str
    valor: object


@dataclass
class Impresion(Nodo):
    expresion: object


@dataclass
class Si(Nodo):
    condicion: object
    cuerpo_si: list
    cuerpo_sino: list = field(default_factory=list)  # lista vacía si no hay 'sino'


# --------------------------------------------------------------------------
# Expresiones
# --------------------------------------------------------------------------

@dataclass
class BinOp(Nodo):
    operador: str             # '+', '-', '*', '/', '<', '>', '<=', '>=', '==', '!='
    izquierda: object
    derecha: object


@dataclass
class UnarioMenos(Nodo):
    operando: object


@dataclass
class NumeroLiteral(Nodo):
    valor: float
    unidad: str = None        # None si es un escalar sin unidad


@dataclass
class CadenaLiteral(Nodo):
    valor: str


@dataclass
class Identificador(Nodo):
    nombre: str


@dataclass
class Convertir(Nodo):
    expresion: object
    unidad_destino: str
