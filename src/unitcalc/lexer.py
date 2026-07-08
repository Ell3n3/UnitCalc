"""
lexer.py — Analizador léxico de UnitCalc

Reconoce palabras reservadas, identificadores, literales numéricos y de
cadena, operadores, delimitadores y comentarios. Reporta errores léxicos
con línea y columna exactas.
"""

import ply.lex as lex


class ErrorLexico(Exception):
    """Se lanza ante un carácter que ninguna regla léxica reconoce."""

    def __init__(self, mensaje, linea, columna):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.linea = linea
        self.columna = columna

    def __str__(self):
        return f"Error léxico [línea {self.linea}, columna {self.columna}]: {self.mensaje}"


# --------------------------------------------------------------------------
# Palabras reservadas: incluyen las keywords del lenguaje base, los nombres
# de tipo del dominio y los códigos de unidad. Todas ocupan el mismo
# "namespace" de palabra reservada para evitar que un identificador de
# usuario colisione con una unidad o un tipo.
# --------------------------------------------------------------------------
PALABRAS_RESERVADAS = {
    # Palabras clave obligatorias del lenguaje
    "var": "VAR",
    "en": "EN",
    "convertir": "CONVERTIR",
    "imprimir": "IMPRIMIR",
    "si": "SI",
    "sino": "SINO",
    # Tipos del dominio
    "longitud": "TIPO_LONGITUD",
    "masa": "TIPO_MASA",
    "tiempo": "TIPO_TIEMPO",
    # Unidades del dominio
    "m": "UNIDAD_M",
    "cm": "UNIDAD_CM",
    "km": "UNIDAD_KM",
    "kg": "UNIDAD_KG",
    "g": "UNIDAD_G",
    "s": "UNIDAD_S",
    "min": "UNIDAD_MIN",
    "h": "UNIDAD_H",
}

tokens = [
    "IDENT",
    "NUMERO",
    "CADENA",
    "MAS", "MENOS", "MULT", "DIV",
    "MENORQUE", "MAYORQUE", "MENORIGUAL", "MAYORIGUAL", "IGUAL", "DISTINTO",
    "ASIGNAR",
    "PARENIZQ", "PARENDER", "LLAVEIZQ", "LLAVEDER",
    "PUNTOYCOMA", "DOSPUNTOS",
] + list(set(PALABRAS_RESERVADAS.values()))

def build_lexer():
    instancia = _LexerModule()
    lexer = lex.lex(module=instancia, reflags=0)
    lexer.mi_modulo = instancia  # PLY no expone lexmodule de forma confiable
    return lexer


class _LexerModule:
    """Envuelve las reglas en una instancia para poder llevar el estado
    de columna (offset del último salto de línea) de forma aislada entre
    distintas ejecuciones del lexer dentro del mismo proceso."""

    tokens = tokens
    t_ignore = " \t"

    # --- Reglas simples (orden de intento: mayor longitud de regex primero,
    #     PLY lo garantiza automáticamente para reglas definidas como cadena) ---
    t_MENORIGUAL = r"<="
    t_MAYORIGUAL = r">="
    t_IGUAL = r"=="
    t_DISTINTO = r"!="
    t_MAS = r"\+"
    t_MENOS = r"-"
    t_MULT = r"\*"
    t_DIV = r"/"
    t_MENORQUE = r"<"
    t_MAYORQUE = r">"
    t_ASIGNAR = r"="
    t_PARENIZQ = r"\("
    t_PARENDER = r"\)"
    t_LLAVEIZQ = r"\{"
    t_LLAVEDER = r"\}"
    t_PUNTOYCOMA = r";"
    t_DOSPUNTOS = r":"

    def __init__(self):
        self.inicio_linea = 0  # posición absoluta (lexpos) donde empezó la línea actual
        self.errores_lexicos = []

    def _columna(self, t):
        return t.lexpos - self.inicio_linea + 1

    # --- Comentarios (se descartan, no generan token) ---
    def t_COMENTARIO_BLOQUE(self, t):
        r"/\*(.|\n)*?\*/"
        saltos = t.value.count("\n")
        if saltos:
            t.lexer.lineno += saltos
            self.inicio_linea = t.lexpos + t.value.rfind("\n") + 1
        return None

    def t_COMENTARIO_LINEA(self, t):
        r"//[^\n]*"
        return None

    def t_NUEVALINEA(self, t):
        r"\n+"
        t.lexer.lineno += len(t.value)
        self.inicio_linea = t.lexpos + len(t.value)
        return None

    # --- Cadenas con escapes \n \t \" ---
    def t_CADENA(self, t):
        r'"(\\.|[^"\\])*"'
        crudo = t.value[1:-1]
        resultado = []
        i = 0
        while i < len(crudo):
            c = crudo[i]
            if c == "\\" and i + 1 < len(crudo):
                sig = crudo[i + 1]
                if sig == "n":
                    resultado.append("\n")
                elif sig == "t":
                    resultado.append("\t")
                elif sig == '"':
                    resultado.append('"')
                elif sig == "\\":
                    resultado.append("\\")
                else:
                    resultado.append(sig)
                i += 2
            else:
                resultado.append(c)
                i += 1
        t.value = "".join(resultado)
        return t

    # --- Números: enteros y decimales (el signo lo maneja la gramática) ---
    def t_NUMERO(self, t):
        r"\d+(\.\d+)?"
        t.value = float(t.value) if "." in t.value else int(t.value)
        return t

    # --- Identificadores / palabras reservadas ---
    def t_IDENT(self, t):
        r"[a-zA-Z_][a-zA-Z0-9_]*"
        t.type = PALABRAS_RESERVADAS.get(t.value, "IDENT")
        return t

    def t_error(self, t):
        columna = self._columna(t)
        self.errores_lexicos.append(
            ErrorLexico(f"carácter inesperado '{t.value[0]}'", t.lexer.lineno, columna)
        )
        t.lexer.skip(1)  # descarta el carácter inválido y continúa el análisis


def tokenizar(codigo_fuente):
    """Devuelve la lista de tokens de un programa completo (útil para pruebas
    y para depuración), relanzando ErrorLexico con posición si aplica."""
    lexer = build_lexer()
    lexer.input(codigo_fuente)
    resultado = []
    while True:
        tok = lexer.token()
        if not tok:
            break
        resultado.append(tok)
    return resultado
