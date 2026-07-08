// Programa de prueba: sintácticamente correcto, pero semánticamente inválido.
// Suma valores de tipos dimensionales incompatibles ('masa' y 'longitud').

var peso : masa = 5 kg;
var altura : longitud = 1.7 m;
imprimir peso + altura;

// Además: uso de variable no declarada y conversión entre tipos distintos.
imprimir velocidad;
imprimir convertir (5 kg) en m;
