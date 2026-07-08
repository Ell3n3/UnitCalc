"""
parser.py — Analizador sintáctico de UnitCalc.

Gramática LALR(1) construida con ply.yacc, implementada en capas explícitas
de precedencia (relacional > aditiva > multiplicativa > unaria) para que la
gramática EBNF documentada coincida 1:1 con las reglas de producción de
este archivo, sin depender de la tabla %precedence de PLY.

Implementa recuperación de errores en modo pánico: ante un error
sintáctico, se descartan tokens hasta encontrar ';' o '}' y se continúa
el análisis, acumulando todos los errores encontrados en `self.errores`.
"""

import ply.yacc as yacc

from .lexer import tokens, build_lexer  # noqa: F401  (tokens lo requiere PLY)
from . import ast_nodes as ast


SIMBOLO_LEGIBLE = {
    "PUNTOYCOMA": "';'",
    "LLAVEDER": "'}'",
    "LLAVEIZQ": "'{'",
    "PARENDER": "')'",
    "PARENIZQ": "'('",
    "DOSPUNTOS": "':'",
    "ASIGNAR": "'='",
    "IDENT": "un identificador",
    "NUMERO": "un número",
    "CADENA": "una cadena",
    "VAR": "'var'",
    "IMPRIMIR": "'imprimir'",
    "SI": "'si'",
    "SINO": "'sino'",
    "CONVERTIR": "'convertir'",
    "EN": "'en'",
}


class ErrorSintactico(Exception):
    def __init__(self, mensaje, linea, columna):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.linea = linea
        self.columna = columna

    def __str__(self):
        return f"Error sintáctico [línea {self.linea}, columna {self.columna}]: {self.mensaje}"


class AnalizadorSintactico:
    """Envuelve el parser de PLY en una clase para poder acumular errores
    de una ejecución sin usar estado global de módulo."""

    tokens = tokens

    def __init__(self):
        self.errores = []
        self.lexer_actual = None
        self.parser = yacc.yacc(module=self, debug=False, write_tables=False)

    # ---------------------------------------------------------------- #
    # Utilidad de posición: PLY no da columna directamente, así que la
    # calculamos a partir del lexpos y del último salto de línea visto
    # por nuestro lexer.
    # ---------------------------------------------------------------- #
    def _pos(self, p, indice):
        linea = p.lineno(indice)
        try:
            lexpos = p.lexpos(indice)
        except Exception:
            lexpos = 0
        inicio_linea = getattr(self.lexer_actual, "inicio_linea_por_tok", {}).get(lexpos, 0)
        columna = lexpos - inicio_linea + 1
        return linea, max(columna, 1)

    # ---------------------------------------------------------------- #
    # Programa
    # ---------------------------------------------------------------- #
    def p_programa(self, p):
        "programa : lista_sentencias"
        p[0] = ast.Programa(1, 1, sentencias=p[1])

    def p_lista_sentencias_multiple(self, p):
        "lista_sentencias : lista_sentencias sentencia"
        p[0] = p[1] + ([p[2]] if p[2] is not None else [])

    def p_lista_sentencias_vacia(self, p):
        "lista_sentencias : "
        p[0] = []

    # ---------------------------------------------------------------- #
    # Sentencias
    # ---------------------------------------------------------------- #
    def p_sentencia_declaracion(self, p):
        "sentencia : declaracion"
        p[0] = p[1]

    def p_sentencia_asignacion(self, p):
        "sentencia : asignacion"
        p[0] = p[1]

    def p_sentencia_impresion(self, p):
        "sentencia : impresion"
        p[0] = p[1]

    def p_sentencia_si(self, p):
        "sentencia : si_stmt"
        p[0] = p[1]

    def p_sentencia_error_puntoycoma(self, p):
        "sentencia : error PUNTOYCOMA"
        p[0] = None

    def p_sentencia_error_llavender(self, p):
        "sentencia : error LLAVEDER"
        p[0] = None

    def p_declaracion_con_inicializador(self, p):
        "declaracion : VAR IDENT DOSPUNTOS tipo ASIGNAR expresion PUNTOYCOMA"
        linea, col = self._pos(p, 1)
        p[0] = ast.Declaracion(linea, col, nombre=p[2], tipo=p[4], inicializador=p[6])

    def p_declaracion_sin_inicializador(self, p):
        "declaracion : VAR IDENT DOSPUNTOS tipo PUNTOYCOMA"
        linea, col = self._pos(p, 1)
        p[0] = ast.Declaracion(linea, col, nombre=p[2], tipo=p[4], inicializador=None)

    def p_tipo(self, p):
        """tipo : TIPO_LONGITUD
                | TIPO_MASA
                | TIPO_TIEMPO"""
        p[0] = p[1]

    def p_asignacion(self, p):
        "asignacion : IDENT ASIGNAR expresion PUNTOYCOMA"
        linea, col = self._pos(p, 1)
        p[0] = ast.Asignacion(linea, col, nombre=p[1], valor=p[3])

    def p_impresion(self, p):
        "impresion : IMPRIMIR expresion PUNTOYCOMA"
        linea, col = self._pos(p, 1)
        p[0] = ast.Impresion(linea, col, expresion=p[2])

    def p_si_sin_sino(self, p):
        "si_stmt : SI expresion LLAVEIZQ lista_sentencias LLAVEDER"
        linea, col = self._pos(p, 1)
        p[0] = ast.Si(linea, col, condicion=p[2], cuerpo_si=p[4], cuerpo_sino=[])

    def p_si_con_sino(self, p):
        "si_stmt : SI expresion LLAVEIZQ lista_sentencias LLAVEDER SINO LLAVEIZQ lista_sentencias LLAVEDER"
        linea, col = self._pos(p, 1)
        p[0] = ast.Si(linea, col, condicion=p[2], cuerpo_si=p[4], cuerpo_sino=p[8])

    # ---------------------------------------------------------------- #
    # Expresiones — niveles explícitos de precedencia
    # ---------------------------------------------------------------- #
    def p_expresion(self, p):
        "expresion : expr_relacional"
        p[0] = p[1]

    def p_expr_relacional_binaria(self, p):
        """expr_relacional : expr_aditiva MENORQUE expr_aditiva
                            | expr_aditiva MAYORQUE expr_aditiva
                            | expr_aditiva MENORIGUAL expr_aditiva
                            | expr_aditiva MAYORIGUAL expr_aditiva
                            | expr_aditiva IGUAL expr_aditiva
                            | expr_aditiva DISTINTO expr_aditiva"""
        linea, col = self._pos(p, 2)
        p[0] = ast.BinOp(linea, col, operador=p[2], izquierda=p[1], derecha=p[3])

    def p_expr_relacional_simple(self, p):
        "expr_relacional : expr_aditiva"
        p[0] = p[1]

    def p_expr_aditiva_binaria(self, p):
        """expr_aditiva : expr_aditiva MAS expr_multiplicativa
                         | expr_aditiva MENOS expr_multiplicativa"""
        linea, col = self._pos(p, 2)
        p[0] = ast.BinOp(linea, col, operador=p[2], izquierda=p[1], derecha=p[3])

    def p_expr_aditiva_simple(self, p):
        "expr_aditiva : expr_multiplicativa"
        p[0] = p[1]

    def p_expr_multiplicativa_binaria(self, p):
        """expr_multiplicativa : expr_multiplicativa MULT expr_unaria
                                | expr_multiplicativa DIV expr_unaria"""
        linea, col = self._pos(p, 2)
        p[0] = ast.BinOp(linea, col, operador=p[2], izquierda=p[1], derecha=p[3])

    def p_expr_multiplicativa_simple(self, p):
        "expr_multiplicativa : expr_unaria"
        p[0] = p[1]

    def p_expr_unaria_menos(self, p):
        "expr_unaria : MENOS expr_unaria"
        linea, col = self._pos(p, 1)
        p[0] = ast.UnarioMenos(linea, col, operando=p[2])

    def p_expr_unaria_simple(self, p):
        "expr_unaria : primaria"
        p[0] = p[1]

    def p_primaria_numero(self, p):
        "primaria : NUMERO"
        linea, col = self._pos(p, 1)
        p[0] = ast.NumeroLiteral(linea, col, valor=p[1], unidad=None)

    def p_primaria_numero_con_unidad(self, p):
        "primaria : NUMERO unidad"
        linea, col = self._pos(p, 1)
        p[0] = ast.NumeroLiteral(linea, col, valor=p[1], unidad=p[2])

    def p_primaria_ident(self, p):
        "primaria : IDENT"
        linea, col = self._pos(p, 1)
        p[0] = ast.Identificador(linea, col, nombre=p[1])

    def p_primaria_cadena(self, p):
        "primaria : CADENA"
        linea, col = self._pos(p, 1)
        p[0] = ast.CadenaLiteral(linea, col, valor=p[1])

    def p_primaria_convertir(self, p):
        "primaria : CONVERTIR expresion EN unidad"
        linea, col = self._pos(p, 1)
        p[0] = ast.Convertir(linea, col, expresion=p[2], unidad_destino=p[4])

    def p_primaria_parentesis(self, p):
        "primaria : PARENIZQ expresion PARENDER"
        p[0] = p[2]

    def p_unidad(self, p):
        """unidad : UNIDAD_M
                   | UNIDAD_CM
                   | UNIDAD_KM
                   | UNIDAD_KG
                   | UNIDAD_G
                   | UNIDAD_S
                   | UNIDAD_MIN
                   | UNIDAD_H"""
        p[0] = p[1]

    # ---------------------------------------------------------------- #
    # Manejo de errores sintácticos (modo pánico)
    # ---------------------------------------------------------------- #
    def p_error(self, p):
        if p is None:
            self.errores.append(
                ErrorSintactico("fin de archivo inesperado, el programa quedó incompleto",
                                 -1, -1)
            )
            return

        linea, col = self._pos_tok(p)
        esperados = self._tokens_esperados()
        if esperados:
            vistos = []
            for e in esperados:
                if e not in vistos:
                    vistos.append(e)
            legibles = " o ".join(vistos)
            mensaje = f"se esperaba {legibles} antes de '{p.value}'"
        else:
            mensaje = f"símbolo inesperado '{p.value}'"

        self.errores.append(ErrorSintactico(mensaje, linea, col))

        # --- Recuperación en modo pánico: descartar hasta ';' o '}' ---
        parser = self.parser
        tok = None
        while True:
            tok = parser.token()
            if not tok or tok.type in ("PUNTOYCOMA", "LLAVEDER"):
                break
        parser.errok()
        return tok

    def _pos_tok(self, p):
        lexpos = p.lexpos
        inicio_linea = getattr(self.lexer_actual, "inicio_linea_por_tok", {}).get(lexpos, 0)
        columna = lexpos - inicio_linea + 1
        return p.lineno, max(columna, 1)

    # Orden de preferencia para mostrar como "se esperaba": priorizamos
    # tokens estructurales (los más accionables para corregir el programa)
    # sobre operadores genéricos, y limitamos la cantidad mostrada para que
    # el mensaje sea legible en vez de enumerar todo el conjunto LALR.
    _ORDEN_PREFERENCIA = [
        "PUNTOYCOMA", "LLAVEDER", "LLAVEIZQ", "PARENDER", "DOSPUNTOS",
        "ASIGNAR", "EN", "SI", "SINO", "VAR", "IMPRIMIR", "CONVERTIR",
    ]

    def _tokens_esperados(self):
        """Consulta la tabla de acción LALR para el estado actual del parser
        y devuelve, como máximo, los dos símbolos terminales más útiles que
        habrían sido válidos en ese punto."""
        try:
            estado = self.parser.state
            acciones = self.parser.action.get(estado, {})
            todos = [t for t in acciones if t != "error"]
            ordenados = sorted(
                todos,
                key=lambda t: self._ORDEN_PREFERENCIA.index(t)
                if t in self._ORDEN_PREFERENCIA else len(self._ORDEN_PREFERENCIA),
            )
            elegidos = ordenados[:2] if ordenados else []
            return [SIMBOLO_LEGIBLE.get(t, f"'{t}'") for t in elegidos]
        except Exception:
            return []

    # ---------------------------------------------------------------- #
    # API pública
    # ---------------------------------------------------------------- #
    def analizar(self, codigo_fuente):
        """Tokeniza y parsea `codigo_fuente`. Devuelve (ast_programa,
        errores_lexicos, errores_sintacticos)."""
        self.errores = []
        lexer = build_lexer()

        inicio_linea_por_tok = {}
        self.lexer_actual = type("Contenedor", (), {})()
        self.lexer_actual.inicio_linea_por_tok = inicio_linea_por_tok

        original_token = lexer.token
        modulo = getattr(lexer, "mi_modulo", None)
        self.lexer_actual_instancia = modulo

        def token_envuelto():
            tok = original_token()
            if tok is not None:
                base = getattr(modulo, "inicio_linea", 0) if modulo else 0
                inicio_linea_por_tok[tok.lexpos] = base
            return tok

        lexer.token = token_envuelto

        resultado = self.parser.parse(codigo_fuente, lexer=lexer)

        errores_lexicos = list(self.lexer_actual_instancia.errores_lexicos) if hasattr(
            self, "lexer_actual_instancia") else []
        return resultado, errores_lexicos, self.errores
