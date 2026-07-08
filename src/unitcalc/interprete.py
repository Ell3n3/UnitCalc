"""
interprete.py — Intérprete simple de UnitCalc (opcional).

No forma parte de los tres requisitos obligatorios del proyecto (léxico,
sintáctico, semántico); se incluye como demostración de que, una vez que
un programa pasa las tres validaciones, su significado está completamente
determinado. Solo se ejecuta sobre programas que ya pasaron el análisis
semántico sin errores.

Los valores dimensionales se representan internamente en su unidad base
(m, kg, s) y se convierten a la unidad de impresión solo al mostrarlos.
"""

from . import ast_nodes as ast
from .semantic import UNIDADES, UNIDAD_BASE_DE_TIPO


class Cantidad:
    """Un valor con tipo dimensional, guardado internamente en su unidad
    base. `unidad_preferida` es solo para decidir en qué unidad imprimir
    si no se pide una conversión explícita."""

    def __init__(self, valor_base, tipo_dimensional, unidad_preferida):
        self.valor_base = valor_base
        self.tipo = tipo_dimensional
        self.unidad_preferida = unidad_preferida

    def en_unidad(self, unidad):
        _, factor = UNIDADES[unidad]
        return self.valor_base / factor

    def __repr__(self):
        valor_mostrado = self.en_unidad(self.unidad_preferida)
        if float(valor_mostrado).is_integer():
            valor_mostrado = int(valor_mostrado)
        return f"{valor_mostrado} {self.unidad_preferida}"


class Entorno:
    def __init__(self, padre=None):
        self.padre = padre
        self.valores = {}

    def declarar(self, nombre, valor):
        self.valores[nombre] = valor

    def asignar(self, nombre, valor):
        entorno = self
        while entorno is not None:
            if nombre in entorno.valores:
                entorno.valores[nombre] = valor
                return
            entorno = entorno.padre
        raise RuntimeError(f"variable '{nombre}' no declarada (no debería ocurrir tras el análisis semántico)")

    def obtener(self, nombre):
        entorno = self
        while entorno is not None:
            if nombre in entorno.valores:
                return entorno.valores[nombre]
            entorno = entorno.padre
        raise RuntimeError(f"variable '{nombre}' no declarada (no debería ocurrir tras el análisis semántico)")


class Interprete:
    def __init__(self, escritor=print):
        self.escritor = escritor

    def ejecutar(self, programa: ast.Programa):
        entorno = Entorno()
        for sentencia in programa.sentencias:
            self._sentencia(sentencia, entorno)

    def _sentencia(self, nodo, entorno):
        if isinstance(nodo, ast.Declaracion):
            valor = self._valor_inicial(nodo, entorno)
            entorno.declarar(nodo.nombre, valor)
        elif isinstance(nodo, ast.Asignacion):
            entorno.asignar(nodo.nombre, self._evaluar(nodo.valor, entorno))
        elif isinstance(nodo, ast.Impresion):
            valor = self._evaluar(nodo.expresion, entorno)
            self.escritor(self._formatear(valor))
        elif isinstance(nodo, ast.Si):
            condicion = self._evaluar(nodo.condicion, entorno)
            rama = nodo.cuerpo_si if condicion else nodo.cuerpo_sino
            interno = Entorno(padre=entorno)
            for s in rama:
                self._sentencia(s, interno)
        else:
            raise AssertionError(f"Nodo de sentencia desconocido: {nodo}")

    def _valor_inicial(self, nodo: ast.Declaracion, entorno):
        if nodo.inicializador is None:
            return None
        return self._evaluar(nodo.inicializador, entorno)

    def _formatear(self, valor):
        if isinstance(valor, Cantidad):
            return repr(valor)
        if isinstance(valor, bool):
            return "verdadero" if valor else "falso"
        if isinstance(valor, float) and valor.is_integer():
            return str(int(valor))
        return str(valor)

    def _evaluar(self, nodo, entorno):
        if isinstance(nodo, ast.NumeroLiteral):
            if nodo.unidad is None:
                return float(nodo.valor)
            tipo_dim, factor = UNIDADES[nodo.unidad]
            return Cantidad(nodo.valor * factor, tipo_dim, nodo.unidad)

        if isinstance(nodo, ast.CadenaLiteral):
            return nodo.valor

        if isinstance(nodo, ast.Identificador):
            return entorno.obtener(nodo.nombre)

        if isinstance(nodo, ast.UnarioMenos):
            valor = self._evaluar(nodo.operando, entorno)
            if isinstance(valor, Cantidad):
                return Cantidad(-valor.valor_base, valor.tipo, valor.unidad_preferida)
            return -valor

        if isinstance(nodo, ast.Convertir):
            valor = self._evaluar(nodo.expresion, entorno)
            return Cantidad(valor.valor_base, valor.tipo, nodo.unidad_destino)

        if isinstance(nodo, ast.BinOp):
            return self._binop(nodo, entorno)

        raise AssertionError(f"Nodo de expresión desconocido: {nodo}")

    def _binop(self, nodo: ast.BinOp, entorno):
        izq = self._evaluar(nodo.izquierda, entorno)
        der = self._evaluar(nodo.derecha, entorno)
        op = nodo.operador

        def num(v):
            return v.valor_base if isinstance(v, Cantidad) else v

        if op == "+":
            if isinstance(izq, Cantidad):
                return Cantidad(izq.valor_base + der.valor_base, izq.tipo, izq.unidad_preferida)
            return izq + der
        if op == "-":
            if isinstance(izq, Cantidad):
                return Cantidad(izq.valor_base - der.valor_base, izq.tipo, izq.unidad_preferida)
            return izq - der
        if op == "*":
            if isinstance(izq, Cantidad):
                return Cantidad(izq.valor_base * num(der), izq.tipo, izq.unidad_preferida)
            if isinstance(der, Cantidad):
                return Cantidad(der.valor_base * num(izq), der.tipo, der.unidad_preferida)
            return izq * der
        if op == "/":
            if isinstance(izq, Cantidad):
                return Cantidad(izq.valor_base / num(der), izq.tipo, izq.unidad_preferida)
            return izq / der

        # Comparaciones: comparamos siempre en unidad base
        izq_n, der_n = num(izq), num(der)
        if op == "<":
            return izq_n < der_n
        if op == ">":
            return izq_n > der_n
        if op == "<=":
            return izq_n <= der_n
        if op == ">=":
            return izq_n >= der_n
        if op == "==":
            return izq_n == der_n
        if op == "!=":
            return izq_n != der_n

        raise AssertionError(f"Operador desconocido: {op}")
