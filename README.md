# UnitCalc

Analizador léxico, sintáctico y semántico para **UnitCalc**, un lenguaje de
dominio específico para hacer cálculos con unidades físicas (longitud, masa,
tiempo) sin perder el control dimensional de las operaciones.

Proyecto final — Asignatura Compiladores. Implementado en **Python 3** con
**PLY (Python Lex-Yacc)** como generador de analizador léxico/sintáctico.

## Requisitos

- Python 3.10 o superior
- La librería `ply` (Python Lex-Yacc)

## Instalación

```bash
python3 -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Ejecución

Desde la carpeta `src/`, con el paquete `unitcalc` en el `PYTHONPATH`:

```bash
cd src
python3 -m unitcalc ../pruebas/prueba_valida.uc
```

Para además **ejecutar** el programa (si es válido) y ver su salida real:

```bash
python3 -m unitcalc ../pruebas/prueba_valida.uc --ejecutar
```

### Ejemplos con los tres casos de prueba requeridos

```bash
# Programa válido en las tres fases
python3 -m unitcalc ../pruebas/prueba_valida.uc --ejecutar

# Programa con error sintáctico (falta un ';')
python3 -m unitcalc ../pruebas/prueba_error_sintactico.uc

# Programa sintácticamente correcto pero semánticamente inválido
python3 -m unitcalc ../pruebas/prueba_error_semantico.uc
```

## Estructura del proyecto

```
UnitCalc/
├── README.md
├── requirements.txt
├── documento_tecnico.pdf        # Documento técnico completo (ver también .md)
├── documento_tecnico.md
├── src/
│   └── unitcalc/
│       ├── __init__.py
│       ├── __main__.py          # Permite `python -m unitcalc`
│       ├── main.py              # CLI: orquesta las 3 fases
│       ├── lexer.py             # Analizador léxico (PLY lex)
│       ├── parser.py            # Analizador sintáctico (PLY yacc) + AST
│       ├── ast_nodes.py          # Definición de los nodos del AST
│       ├── semantic.py          # Analizador semántico (tabla de símbolos, tipos)
│       └── interprete.py        # Intérprete opcional (no es requisito del proyecto)
└── pruebas/
    ├── prueba_valida.uc
    ├── prueba_error_sintactico.uc
    └── prueba_error_semantico.uc
```

## El lenguaje UnitCalc en 30 segundos

```
var distancia : longitud = 100 m;
var tiempo_viaje : tiempo = 2 h;

imprimir convertir distancia en km;

si distancia > 50 m {
    imprimir "Es lejos";
} sino {
    imprimir "Es cerca";
}
```

Palabras reservadas: `var`, `en`, `convertir`, `imprimir`, `si`, `sino`.
Tipos del dominio: `longitud` (m, cm, km), `masa` (kg, g), `tiempo` (s, min, h).

Ver `documento_tecnico.pdf` para la gramática EBNF completa, la tabla de
tokens y la explicación detallada de cada regla semántica.

## Notas de diseño

- Se eligió **PLY** como generador porque el lenguaje de implementación
  sugerido incluía Python, y PLY permite escribir la gramática como
  docstrings de funciones Python, manteniendo léxico, sintaxis y AST en un
  solo repositorio sin herramientas externas de build.
- La gramática de expresiones está escrita en capas explícitas
  (relacional → aditiva → multiplicativa → unaria → primaria) en lugar de
  usar la tabla de precedencia `%precedence` de PLY, para que las reglas de
  producción coincidan literalmente con la gramática EBNF documentada.
- El intérprete (`interprete.py`) **no es un requisito** del proyecto — se
  incluye únicamente para poder demostrar en la defensa oral que un
  programa que pasa las tres validaciones tiene un significado ejecutable
  bien definido.
