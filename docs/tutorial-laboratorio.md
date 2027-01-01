# Datos de laboratorio

Cuelgas pesos de un muelle y mides cuánto se alarga. **¿Cuánto vale su constante, y con qué incertidumbre?** Los datos son inventados.

Aprenderás a escribir columnas de datos con su ±, a ajustar una recta y a dibujarla.

$$F = k\,d$$

## Las medidas

Una columna es una lista entre corchetes, con el ± y la unidad detrás:

```sx
F = [1, 2, 3, 4, 5] ± 0.02 [N]
d = [12.1, 24.5, 36.2, 48.9, 60.8] ± 0.5 [mm]
```

Si tienes los datos en un CSV, `columnas('datos.csv')` los lee.

## La constante, punto a punto

Las operaciones se hacen fila a fila, y el ± se propaga solo:

```sx
k_i = F/d [N/m]                     // [83 ± 4, 82 ± 2, 83 ± 1, 81.8 ± 0.9, 82.2 ± 0.8] N/m
media(k_i)                          // 82.2 ± 0.9 N/m
```

Los primeros puntos tienen más incertidumbre: medio milímetro pesa mucho cuando el muelle solo se ha alargado doce.

## La recta

Mejor que la media es ajustar una recta a todos los puntos. La pendiente es la constante:

$$F = m\,d + b \qquad m = \frac{\sum (d_i - \bar d)(F_i - \bar F)}{\sum (d_i - \bar d)^2}$$

```sx
aj = ajuste_lineal(d, F)
k = aj.m [N/m]                      // 82 ± 1 N/m
aj.b                                // 0.00 ± 0.05 N
aj.r2                               // 0.9999 ± 0.0003
```

- **k = 82 ± 1 N/m.**
- La ordenada es cero dentro de su incertidumbre, como debe ser: sin peso, el muelle no se alarga.
- Hay dos incertidumbres posibles: la que viene de los ± de cada lectura y la que sale de la dispersión de los puntos alrededor de la recta. Sextant enseña las dos y se queda con la mayor.

## La tabla y la gráfica

```sx
datos = tabla_datos(d, F, k_i)
recta = plot(d, F, aj)              // ▸ gráfica 2D
```

Con `Ctrl+G` en la línea de `recta` se abre la gráfica, con sus barras de error.

<img src="capturas/tutorial-laboratorio.svg" alt="Puntos medidos y la recta del ajuste en el visor de Sextant" width="100%">

## Ahora tú

¿Cuánto se alargaría el muelle con 3.5 N?

??? tip "Solución"

    Divide por la constante. El ± de `k` se propaga:

    ```sx
    F_2 = 3.5 [N]
    d_2 = F_2/k [mm]                    // 42.6 ± 0.6 mm
    ```

**Para seguir**: pasa estos números a tu memoria con [Un informe en LaTeX](tutorial-informe.md), o mira los demás ajustes en [Estadística](estadistica.md) y los errores de aparato en [Columnas de datos](hoja.md#columnas-de-datos).
