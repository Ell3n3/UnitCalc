// Programa de prueba: válido en las tres fases (léxica, sintáctica, semántica)

var distancia : longitud = 100 m;
var tiempo_viaje : tiempo = 2 h;
var peso : masa = 5 kg;

imprimir convertir distancia en km;
imprimir convertir tiempo_viaje en min;

si distancia > 50 m {
    imprimir "Es lejos";
} sino {
    imprimir "Es cerca";
}

var doble_distancia : longitud = 2 * distancia;
imprimir doble_distancia;

/* Prueba de reasignación y de comparación entre escalares */
var contador : longitud = 0 m;
contador = distancia - 40 m;
imprimir contador;

si 10 >= 5 {
    imprimir "diez es mayor o igual que cinco";
}
