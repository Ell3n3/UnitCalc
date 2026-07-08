"""
main.py — Punto de entrada de línea de comandos del analizador de UnitCalc.

Uso:
    python -m unitcalc archivo.uc
    python -m unitcalc archivo.uc --ejecutar   (además de validar, interpreta)
"""

import sys
import argparse

from .parser import AnalizadorSintactico
from .semantic import AnalizadorSemantico
from .interprete import Interprete
from .lexer import ErrorLexico


def analizar_archivo(ruta, ejecutar=False):
    with open(ruta, "r", encoding="utf-8") as f:
        codigo = f.read()

    print(f"=== Analizando {ruta} ===\n")

    analizador_sintactico = AnalizadorSintactico()
    ast_programa, errores_lexicos, errores_sintacticos = analizador_sintactico.analizar(codigo)

    if errores_lexicos:
        print(f"Se encontraron {len(errores_lexicos)} error(es) léxico(s):\n")
        for err in errores_lexicos:
            print(f"  {err}")
        print()

    if errores_sintacticos:
        print(f"Se encontraron {len(errores_sintacticos)} error(es) sintáctico(s):\n")
        for err in errores_sintacticos:
            print(f"  {err}")
        print()

    if ast_programa is None:
        print("No se pudo construir un AST utilizable. Análisis detenido.")
        return 1

    analizador_semantico = AnalizadorSemantico()
    errores_semanticos = analizador_semantico.analizar(ast_programa)

    if errores_semanticos:
        print(f"Se encontraron {len(errores_semanticos)} error(es) semántico(s):\n")
        for err in errores_semanticos:
            print(f"  {err}")
        print()

    if not errores_lexicos and not errores_sintacticos and not errores_semanticos:
        print("✔ El programa es léxica, sintáctica y semánticamente válido.\n")
        if ejecutar:
            print("=== Salida del programa ===")
            Interprete().ejecutar(ast_programa)
        return 0

    print("✘ El programa tiene errores. Ver detalle arriba.")
    return 1


def main():
    parser = argparse.ArgumentParser(description="Analizador de UnitCalc")
    parser.add_argument("archivo", help="Archivo .uc a analizar")
    parser.add_argument("--ejecutar", action="store_true",
                         help="Si el programa es válido, además lo interpreta y muestra su salida")
    args = parser.parse_args()

    codigo_salida = analizar_archivo(args.archivo, ejecutar=args.ejecutar)
    sys.exit(codigo_salida)


if __name__ == "__main__":
    main()
