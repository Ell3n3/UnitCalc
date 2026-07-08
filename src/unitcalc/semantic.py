"""
semantic.py — Analizador semántico de UnitCalc.

Implementa:
  - Tabla de símbolos con ámbitos anidados (una pila de diccionarios).
  - Chequeo de tipos en expresiones, asignaciones e impresión.
  - Las reglas propias del dominio:
      1) Compatibilidad dimensional en + / - y en comparaciones.
      2) Conversión solo entre unidades del mismo tipo dimensional.
      3) Multiplicación por escalar válida; cantidad * cantidad es error.
  - Detección obligatoria de:
      - variable usada sin declarar
      - variable redeclarada en el mismo ámbito
      - tipos incompatibles en operaciones
      - uso de variable antes de asignarle un valor
"""

from . import ast_nodes as ast


# --------------------------------------------------------------------------
# Unidades del dominio: unidad -> (tipo dimensional, factor a unidad base)
# --------------------------------------------------------------------------
UNIDADES = {
    "m":  ("longitud", 1.0),
    "cm": ("longitud", 0.01),
    "km": ("longitud", 1000.0),
    "kg": ("masa", 1.0),
    "g":  ("masa", 0.001),
    "s":  ("tiempo", 1.0),
    "min": ("tiempo", 60.0),
    "h":  ("tiempo", 3600.0),
}

UNIDAD_BASE_DE_TIPO = {
    "longitud": "m",
    "masa": "kg",
    "tiempo": "s",
}


class ErrorSemantico(Exception):
    def __init__(self, mensaje, linea, columna):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.linea = linea
        self.columna = columna

    def __str__(self):
        return f"Error semántico [línea {self.linea}, columna {self.columna}]: {self.mensaje}"


class TipoCantidad:
    """Representa el tipo estático de un valor de tipo dimensional (con
    unidad), por ejemplo: TipoCantidad('longitud')."""

    def __init__(self, tipo_dimensional):
        self.tipo = tipo_dimensional

    def __eq__(self, otro):
        return isinstance(otro, TipoCantidad) and self.tipo == otro.tipo

    def __repr__(self):
        return f"'{self.tipo}'"


class TipoEscalar:
    def __eq__(self, otro):
        return isinstance(otro, TipoEscalar)

    def __repr__(self):
        return "'escalar'"


class TipoCadena:
    def __eq__(self, otro):
        return isinstance(otro, TipoCadena)

    def __repr__(self):
        return "'cadena'"


class TipoBooleano:
    def __eq__(self, otro):
        return isinstance(otro, TipoBooleano)

    def __repr__(self):
        return "'booleano'"


class TablaDeSimbolos:
    """Pila de ámbitos. Cada ámbito es un diccionario nombre -> info."""

    def __init__(self):
        self.ambitos = [dict()]

    def entrar_ambito(self):
        self.ambitos.append(dict())

    def salir_ambito(self):
        self.ambitos.pop()

    def declarar(self, nombre, tipo, asignada):
        ambito_actual = self.ambitos[-1]
        if nombre in ambito_actual:
            return False  # ya existe en este mismo ámbito
        ambito_actual[nombre] = {"tipo": tipo, "asignada": asignada}
        return True

    def buscar(self, nombre):
        for ambito in reversed(self.ambitos):
            if nombre in ambito:
                return ambito[nombre]
        return None

    def marcar_asignada(self, nombre):
        for ambito in reversed(self.ambitos):
            if nombre in ambito:
                ambito[nombre]["asignada"] = True
                return True
        return False


class AnalizadorSemantico:
    def __init__(self):
        self.errores = []
        self.tabla = TablaDeSimbolos()

    # ------------------------------------------------------------ #
    # API pública
    # ------------------------------------------------------------ #
    def analizar(self, programa: ast.Programa):
        self.errores = []
        self.tabla = TablaDeSimbolos()
        for sentencia in programa.sentencias:
            self._sentencia(sentencia)
        return self.errores

    # ------------------------------------------------------------ #
    # Sentencias
    # ------------------------------------------------------------ #
    def _sentencia(self, nodo):
        if isinstance(nodo, ast.Declaracion):
            self._declaracion(nodo)
        elif isinstance(nodo, ast.Asignacion):
            self._asignacion(nodo)
        elif isinstance(nodo, ast.Impresion):
            self._tipo_de(nodo.expresion)  # solo para validar la expresión
        elif isinstance(nodo, ast.Si):
            self._si(nodo)
        else:
            raise AssertionError(f"Nodo de sentencia desconocido: {nodo}")

    def _declaracion(self, nodo: ast.Declaracion):
        tipo_declarado = TipoCantidad(nodo.tipo)
        asignada = nodo.inicializador is not None

        if nodo.inicializador is not None:
            tipo_inicial = self._tipo_de(nodo.inicializador)
            if tipo_inicial is not None and tipo_inicial != tipo_declarado:
                self.errores.append(ErrorSemantico(
                    f"no se puede inicializar una variable de tipo '{nodo.tipo}' "
                    f"con un valor de tipo {tipo_inicial}",
                    nodo.linea, nodo.columna,
                ))

        ok = self.tabla.declarar(nodo.nombre, tipo_declarado, asignada)
        if not ok:
            self.errores.append(ErrorSemantico(
                f"la variable '{nodo.nombre}' ya fue declarada en este ámbito",
                nodo.linea, nodo.columna,
            ))

    def _asignacion(self, nodo: ast.Asignacion):
        info = self.tabla.buscar(nodo.nombre)
        if info is None:
            self.errores.append(ErrorSemantico(
                f"la variable '{nodo.nombre}' no ha sido declarada",
                nodo.linea, nodo.columna,
            ))
            # Igual analizamos el lado derecho para reportar otros errores.
            self._tipo_de(nodo.valor)
            return

        tipo_valor = self._tipo_de(nodo.valor)
        if tipo_valor is not None and tipo_valor != info["tipo"]:
            self.errores.append(ErrorSemantico(
                f"no se puede asignar un valor de tipo {tipo_valor} "
                f"a la variable '{nodo.nombre}' de tipo {info['tipo']}",
                nodo.linea, nodo.columna,
            ))
        self.tabla.marcar_asignada(nodo.nombre)

    def _si(self, nodo: ast.Si):
        tipo_cond = self._tipo_de(nodo.condicion)
        if tipo_cond is not None and not isinstance(tipo_cond, (TipoBooleano,)):
            # Se permite cualquier comparación relacional (que produce booleano);
            # una condición que no sea el resultado de una comparación es
            # sospechosa pero no la prohibimos estrictamente, salvo cadenas.
            if isinstance(tipo_cond, TipoCadena):
                self.errores.append(ErrorSemantico(
                    "la condición de 'si' no puede ser de tipo 'cadena'",
                    nodo.linea, nodo.columna,
                ))

        self.tabla.entrar_ambito()
        for sentencia in nodo.cuerpo_si:
            self._sentencia(sentencia)
        self.tabla.salir_ambito()

        if nodo.cuerpo_sino:
            self.tabla.entrar_ambito()
            for sentencia in nodo.cuerpo_sino:
                self._sentencia(sentencia)
            self.tabla.salir_ambito()

    # ------------------------------------------------------------ #
    # Expresiones — devuelven el tipo estático, o None si hubo error
    # (para evitar reportar errores en cascada sobre el mismo valor).
    # ------------------------------------------------------------ #
    def _tipo_de(self, nodo):
        if isinstance(nodo, ast.NumeroLiteral):
            if nodo.unidad is None:
                return TipoEscalar()
            tipo_dim, _ = UNIDADES[nodo.unidad]
            return TipoCantidad(tipo_dim)

        if isinstance(nodo, ast.CadenaLiteral):
            return TipoCadena()

        if isinstance(nodo, ast.Identificador):
            info = self.tabla.buscar(nodo.nombre)
            if info is None:
                self.errores.append(ErrorSemantico(
                    f"la variable '{nodo.nombre}' no ha sido declarada",
                    nodo.linea, nodo.columna,
                ))
                return None
            if not info["asignada"]:
                self.errores.append(ErrorSemantico(
                    f"la variable '{nodo.nombre}' se usa antes de haberle asignado un valor",
                    nodo.linea, nodo.columna,
                ))
                return None
            return info["tipo"]

        if isinstance(nodo, ast.UnarioMenos):
            tipo_operando = self._tipo_de(nodo.operando)
            return tipo_operando

        if isinstance(nodo, ast.Convertir):
            return self._convertir(nodo)

        if isinstance(nodo, ast.BinOp):
            return self._binop(nodo)

        raise AssertionError(f"Nodo de expresión desconocido: {nodo}")

    def _convertir(self, nodo: ast.Convertir):
        tipo_origen = self._tipo_de(nodo.expresion)
        if tipo_origen is None:
            return None

        tipo_destino_dim, _ = UNIDADES[nodo.unidad_destino]

        if not isinstance(tipo_origen, TipoCantidad):
            self.errores.append(ErrorSemantico(
                f"solo se pueden convertir valores de tipo dimensional, "
                f"no {tipo_origen}",
                nodo.linea, nodo.columna,
            ))
            return None

        if tipo_origen.tipo != tipo_destino_dim:
            self.errores.append(ErrorSemantico(
                f"no se puede convertir un valor de tipo '{tipo_origen.tipo}' "
                f"a la unidad '{nodo.unidad_destino}' (tipo '{tipo_destino_dim}')",
                nodo.linea, nodo.columna,
            ))
            return None

        return TipoCantidad(tipo_destino_dim)

    def _binop(self, nodo: ast.BinOp):
        tipo_izq = self._tipo_de(nodo.izquierda)
        tipo_der = self._tipo_de(nodo.derecha)
        if tipo_izq is None or tipo_der is None:
            return None

        operador = nodo.operador

        # --- Suma y resta: exigen el mismo tipo dimensional a ambos lados ---
        if operador in ("+", "-"):
            if isinstance(tipo_izq, TipoCantidad) and isinstance(tipo_der, TipoCantidad):
                if tipo_izq.tipo != tipo_der.tipo:
                    self.errores.append(ErrorSemantico(
                        f"no se pueden {'sumar' if operador == '+' else 'restar'} "
                        f"valores de tipo '{tipo_izq.tipo}' y '{tipo_der.tipo}'",
                        nodo.linea, nodo.columna,
                    ))
                    return None
                return TipoCantidad(tipo_izq.tipo)
            if isinstance(tipo_izq, TipoEscalar) and isinstance(tipo_der, TipoEscalar):
                return TipoEscalar()
            self.errores.append(ErrorSemantico(
                f"operación '{operador}' no permitida entre {tipo_izq} y {tipo_der}",
                nodo.linea, nodo.columna,
            ))
            return None

        # --- Multiplicación: escalar * cantidad (en cualquier orden) o
        #     escalar * escalar; cantidad * cantidad está prohibido para no
        #     introducir unidades compuestas (áreas, etc.) ---
        if operador == "*":
            if isinstance(tipo_izq, TipoEscalar) and isinstance(tipo_der, TipoEscalar):
                return TipoEscalar()
            if isinstance(tipo_izq, TipoEscalar) and isinstance(tipo_der, TipoCantidad):
                return TipoCantidad(tipo_der.tipo)
            if isinstance(tipo_izq, TipoCantidad) and isinstance(tipo_der, TipoEscalar):
                return TipoCantidad(tipo_izq.tipo)
            self.errores.append(ErrorSemantico(
                f"no se puede multiplicar {tipo_izq} por {tipo_der} "
                f"(multiplicar dos cantidades con unidad no está soportado)",
                nodo.linea, nodo.columna,
            ))
            return None

        # --- División: cantidad / escalar, o escalar / escalar ---
        if operador == "/":
            if isinstance(tipo_izq, TipoEscalar) and isinstance(tipo_der, TipoEscalar):
                return TipoEscalar()
            if isinstance(tipo_izq, TipoCantidad) and isinstance(tipo_der, TipoEscalar):
                return TipoCantidad(tipo_izq.tipo)
            self.errores.append(ErrorSemantico(
                f"no se puede dividir {tipo_izq} entre {tipo_der} "
                f"(la división entre dos cantidades —p. ej. para obtener velocidad— "
                f"no está soportada en esta versión del lenguaje)",
                nodo.linea, nodo.columna,
            ))
            return None

        # --- Comparaciones relacionales: exigen el mismo tipo dimensional,
        #     o dos escalares; devuelven booleano ---
        if operador in ("<", ">", "<=", ">=", "==", "!="):
            if isinstance(tipo_izq, TipoCantidad) and isinstance(tipo_der, TipoCantidad):
                if tipo_izq.tipo != tipo_der.tipo:
                    self.errores.append(ErrorSemantico(
                        f"no se pueden comparar valores de tipo '{tipo_izq.tipo}' "
                        f"y '{tipo_der.tipo}'",
                        nodo.linea, nodo.columna,
                    ))
                    return None
                return TipoBooleano()
            if isinstance(tipo_izq, TipoEscalar) and isinstance(tipo_der, TipoEscalar):
                return TipoBooleano()
            self.errores.append(ErrorSemantico(
                f"no se pueden comparar {tipo_izq} y {tipo_der}",
                nodo.linea, nodo.columna,
            ))
            return None

        raise AssertionError(f"Operador binario desconocido: {operador}")
