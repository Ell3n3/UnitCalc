---
title: "UnitCalc"
subtitle: "Documento técnico del analizador — Proyecto Final de Compiladores"
author: "Lenier Álvarez"
date: "Julio de 2026"
lang: es
geometry: margin=2.2cm
fontsize: 11pt
colorlinks: true
linkcolor: RoyalBlue
---

# 1. Descripción del DSL y su propósito

**UnitCalc** es un lenguaje de dominio específico para realizar cálculos con
magnitudes físicas —longitud, masa y tiempo— sin perder el control de sus
unidades. Cada variable se declara con un tipo dimensional explícito
(`longitud`, `masa` o `tiempo`) y un valor literal acompañado de su unidad
(`100 m`, `5 kg`, `2 h`). El analizador verifica, en tiempo de compilación,
que las operaciones aritméticas y las comparaciones respeten la
compatibilidad dimensional: sumar una `longitud` con una `masa`, o convertir
una cantidad a una unidad de un tipo distinto, son errores detectados antes
de ejecutar una sola línea del programa.

El propósito práctico del lenguaje es servir de capa de validación para
cálculos de ingeniería simples donde el error más común —y más difícil de
detectar a simple vista en una hoja de cálculo— es mezclar magnitudes de
naturaleza distinta sin darse cuenta.

# 2. Tabla de tokens

| Categoría | Token(es) | Expresión regular |
|---|---|---|
| Palabras clave | `VAR`, `EN`, `CONVERTIR`, `IMPRIMIR`, `SI`, `SINO` | palabra literal exacta (`var`, `en`, `convertir`, `imprimir`, `si`, `sino`) |
| Tipos del dominio | `TIPO_LONGITUD`, `TIPO_MASA`, `TIPO_TIEMPO` | `longitud`, `masa`, `tiempo` |
| Unidades del dominio | `UNIDAD_M`, `UNIDAD_CM`, `UNIDAD_KM`, `UNIDAD_KG`, `UNIDAD_G`, `UNIDAD_S`, `UNIDAD_MIN`, `UNIDAD_H` | `m`, `cm`, `km`, `kg`, `g`, `s`, `min`, `h` |
| Identificador | `IDENT` | `[a-zA-Z_][a-zA-Z0-9_]*` (si no coincide con una palabra reservada) |
| Número | `NUMERO` | `\d+(\.\d+)?` |
| Cadena | `CADENA` | `"(\\.\|[^"\\])*"` (soporta `\n`, `\t`, `\"`, `\\`) |
| Operadores aritméticos | `MAS`, `MENOS`, `MULT`, `DIV` | `\+`, `-`, `\*`, `/` |
| Operadores relacionales | `MENORQUE`, `MAYORQUE`, `MENORIGUAL`, `MAYORIGUAL`, `IGUAL`, `DISTINTO` | `<`, `>`, `<=`, `>=`, `==`, `!=` |
| Asignación | `ASIGNAR` | `=` |
| Delimitadores | `PARENIZQ`, `PARENDER`, `LLAVEIZQ`, `LLAVEDER`, `PUNTOYCOMA`, `DOSPUNTOS` | `(`, `)`, `{`, `}`, `;`, `:` |
| Comentario de línea | *(descartado)* | `//[^\n]*` |
| Comentario de bloque | *(descartado)* | `/\*(.\|\n)*?\*/` |

La coma no se incluye como delimitador porque ninguna construcción de
UnitCalc requiere listas separadas por comas (no hay llamadas a función con
múltiples argumentos en esta versión del lenguaje).

Todo carácter que no coincide con ninguna regla anterior genera un error
léxico posicional y se descarta, permitiendo que el análisis continúe:

```
Error léxico [línea 2, columna 12]: carácter inesperado '@'
```

# 3. Gramática formal (EBNF)

```ebnf
programa        = { sentencia } ;

sentencia       = declaracion
                | asignacion
                | impresion
                | si_stmt ;

declaracion     = "var" IDENT ":" tipo [ "=" expresion ] ";" ;
tipo            = "longitud" | "masa" | "tiempo" ;

asignacion      = IDENT "=" expresion ";" ;
impresion       = "imprimir" expresion ";" ;

si_stmt         = "si" expresion "{" { sentencia } "}"
                  [ "sino" "{" { sentencia } "}" ] ;

expresion       = expr_relacional ;

expr_relacional = expr_aditiva [ op_relacional expr_aditiva ] ;
op_relacional   = "<" | ">" | "<=" | ">=" | "==" | "!=" ;

expr_aditiva    = expr_multiplicativa
                  { ( "+" | "-" ) expr_multiplicativa } ;

expr_multiplicativa
                = expr_unaria { ( "*" | "/" ) expr_unaria } ;

expr_unaria     = "-" expr_unaria
                | primaria ;

primaria        = NUMERO [ unidad ]
                | IDENT
                | CADENA
                | "convertir" expresion "en" unidad
                | "(" expresion ")" ;

unidad          = "m" | "cm" | "km" | "kg" | "g" | "s" | "min" | "h" ;
```

La gramática está estratificada en cuatro niveles de precedencia explícitos
(relacional, aditivo, multiplicativo, unario), de menor a mayor prioridad de
enlace, de forma que `2 + 3 * 4` se interpreta correctamente como
`2 + (3 * 4)` sin necesidad de declarar precedencias en la tabla de PLY: la
propia estructura recursiva de la gramática resuelve la ambigüedad.

# 4. Reglas semánticas

El analizador semántico mantiene una **tabla de símbolos con ámbitos
anidados** (una pila de diccionarios): cada bloque `si { ... }` / `sino
{ ... }` abre un ámbito nuevo que se descarta al salir del bloque, de modo
que una variable declarada dentro de un `si` no es visible fuera de él, pero
sí puede referirse a variables de ámbitos exteriores.

### 4.1 Reglas generales (obligatorias para todo DSL)

| Regla | Ejemplo de error |
|---|---|
| Variable usada sin declarar | `imprimir velocidad;` sin `var velocidad ...` previo → *"la variable 'velocidad' no ha sido declarada"* |
| Variable redeclarada en el mismo ámbito | `var a: longitud = 5 m; var a: masa = 3 kg;` → *"la variable 'a' ya fue declarada en este ámbito"* |
| Tipos incompatibles en operaciones | `peso + altura` con `peso: masa` y `altura: longitud` → *"no se pueden sumar valores de tipo 'masa' y 'longitud'"* |
| Uso antes de asignación | `var b: longitud; imprimir b;` → *"la variable 'b' se usa antes de haberle asignado un valor"* |

### 4.2 Reglas propias del dominio UnitCalc

1. **Compatibilidad dimensional en `+`/`-` y en comparaciones.** Solo se
   permite sumar, restar o comparar dos valores del mismo tipo dimensional
   (`longitud` con `longitud`, `masa` con `masa`, etc.), o dos escalares
   entre sí. Mezclar tipos distintos es un error semántico:

   ```
   var peso : masa = 5 kg;
   var altura : longitud = 1.7 m;
   imprimir peso + altura;
   ```
   ```
   Error semántico [línea 3, columna 15]: no se pueden sumar valores de
   tipo 'masa' y 'longitud'
   ```

2. **Conversión válida solo entre unidades del mismo tipo dimensional.**
   `convertir` exige que la expresión de origen y la unidad de destino
   pertenezcan al mismo tipo:

   ```
   imprimir convertir (5 kg) en m;
   ```
   ```
   Error semántico [línea 1, columna 10]: no se puede convertir un valor
   de tipo 'masa' a la unidad 'm' (tipo 'longitud')
   ```

3. **Multiplicación por escalar válida; cantidad × cantidad prohibida.**
   `2 * (5 m)` es válido y produce `10 m`, pero multiplicar dos cantidades
   con unidad (`longitud * longitud`) se rechaza para no tener que resolver
   unidades compuestas (áreas, volúmenes) en esta versión del lenguaje:

   ```
   var c : longitud = 5 m;
   var d : longitud = 3 m;
   imprimir c * d;
   ```
   ```
   Error semántico [línea 3, columna 12]: no se puede multiplicar
   'longitud' por 'longitud' (multiplicar dos cantidades con unidad no
   está soportado)
   ```

# 5. Decisiones de diseño y justificación de la herramienta

Se eligió **PLY (Python Lex-Yacc)** como generador de analizador
léxico/sintáctico, dentro de las opciones permitidas, por tres razones:

1. **Coherencia de lenguaje único.** Python es uno de los lenguajes de
   implementación sugeridos, y PLY permite escribir tanto el lexer como el
   parser como código Python puro (funciones con docstrings de expresión
   regular o de producción EBNF), sin necesidad de un paso de generación de
   código externo como sí requieren Flex/Bison o ANTLR. Esto simplifica el
   repositorio: no hay archivos `.l`/`.y` intermedios ni un paso de build
   separado del propio intérprete de Python.

2. **Mensajes de error personalizables.** PLY expone la tabla de acción
   LALR (`parser.action`) y el estado actual del autómata en tiempo de
   error, lo que permitió implementar mensajes de error sintáctico que
   indican explícitamente qué símbolos habrían sido válidos en ese punto
   (`"se esperaba ';' o '{' antes de 'imprimir'"`), en vez de un mensaje
   genérico de "syntax error".

3. **Recuperación de errores en modo pánico simple de implementar.** El
   token especial `error` de PLY, combinado con `parser.errok()` y el
   descarte manual de tokens hasta `;` o `}`, permitió implementar
   recuperación de errores sin tener que reimplementar el algoritmo de
   sincronización desde cero.

La principal desventaja de PLY frente a ANTLR es la ausencia de un modo
visual para depurar conflictos shift/reduce; se mitigó diseñando la
gramática de expresiones en capas explícitas de precedencia (ver §3), lo
que evita casi por completo la necesidad de declarar precedencias
manualmente y reduce la superficie de conflictos posibles.

# 6. Instrucciones para compilar y ejecutar

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Ejecutar el analizador sobre un programa .uc
cd src
python3 -m unitcalc ../pruebas/prueba_valida.uc

# 3. (Opcional) además de validar, interpretar y mostrar la salida real
python3 -m unitcalc ../pruebas/prueba_valida.uc --ejecutar
```

El código de salida del proceso es `0` si el programa es válido en las tres
fases, y `1` si se encontró al menos un error léxico, sintáctico o
semántico (los tres tipos de error se reportan por separado, en ese orden,
antes de detener el análisis).
