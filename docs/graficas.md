# Gráficas 2D y 3D

`plot` dibuja en la terminal y, con `file=`, guarda la gráfica en PDF, SVG o PNG (fondo blanco, listo para LaTeX). Con una variable la gráfica es 2D y con dos es una superficie 3D `z = f(x, y)`. Si no das el rango, va de -10 a 10.

| Escribe | Resultado |
|---|---|
| `plot(sin(x), cos(x), (x, 0, 2*pi))` | dos curvas en la misma gráfica |
| `plot(sin(x)*cos(y), (x, -3, 3), (y, -3, 3))` | superficie 3D, en la vista clásica (elevación 30°, azimut -60°) |
| `plot(rk4(y, 0, 1, 0.2, 1), euler(y, 0, 1, 0.2, 1))` | los puntos de cada método y la solución exacta |
| `plot(rk4_sis("y'' + 4*y = 0", 0, [1, 0], 0.2, 5))` | cada incógnita del sistema (y1 e y2) con su solución exacta |
| `plot(edo("y'' + 4*y = 0", "y(0)=1, y'(0)=0"), (x, 0, 5))` | la solución de `dsolve` |
| `plot(I, V)` | datos: los puntos de dos columnas, con sus barras de error si llevan ± |
| `plot(I, V, f)` | además, la recta de `f = ajuste_lineal(I, V)` |
| `plot(x^2 - y^2, (x, -1, 1), (y, -1, 1), view=(20, 45), file="silla.pdf")` | exporta en 3D con la vista que elijas |

Con datos, las columnas van por parejas, x e y: `plot(t, V1, t, V2)` dibuja dos series, en las unidades de la primera. Los ejes llevan el nombre y la unidad de sus columnas; `xlabel='corriente [A]'` e `ylabel=` los cambian. Las barras son la incertidumbre total, la de cada lectura y la de `comun(...)`. En la terminal, una barra más corta que el punto no se ve; en el PDF, sí.

En la Hoja, una gráfica sale como «▸ gráfica 2D» y `Ctrl+G` la abre en un **visor**; en la CLI, `sextant plot "…"` abre el mismo visor (`sextant calc "plot(…)"` la saca en texto).

| Tecla (en el visor) | Acción |
|---|---|
| `←` / `→` | gira el azimut 10° (con `Shift`, 1°) |
| `↑` / `↓` | cambia la elevación 10° (con `Shift`, 1°) |
| `r` | vuelve a la vista clásica |
| `e` | exporta a PDF, SVG o PNG con la vista que se ve en pantalla; con `Tab` se eligen el [tamaño y los dpi](#tamaño-y-resolución-para-informes) |
| `Esc` | cierra el visor (escribe `ans` para volver a abrirlo) |

Abajo se ve la vista actual como `view=(elev, azim)`, para repetirla después en `plot(..., view=(...))`. En la terminal, la superficie es una malla transparente; en el PDF, una superficie con sombreado.

## Tamaño y resolución para informes

Las gráficas se guardan como figura de revista: letra Times de 9 pt, líneas finas, marcas hacia dentro y colores que se distinguen también en blanco y negro (cada curva lleva su tipo de línea). Detrás del nombre del archivo se elige el tamaño y la resolución:

| Escribe | Guarda |
|---|---|
| `file='g.pdf'` | 12 × 8 cm, que cabe en el ancho de texto de un documento de LaTeX |
| `file='g.pdf 12x6'` | 12 × 6 cm (con `in`, pulgadas: `6x4in`) |
| `file='g.pdf 1x1'`, `4x3`, `16:9` | una proporción, a 12 cm de ancho; `1x1` es cuadrada |
| `file='g.png 12x6 600dpi'` | PNG a 600 dpi (300 si no se dice nada) |
| `file='g.pdf coma'` | los decimales con coma, 0,5; con `punto`, 0.5 |
| `file='12x6 coma'` | nada: sin nombre de archivo, es para cuando la hoja se exporte con [`sextant informe`](informe.md) |

Vale en cualquier `file=` (`plot`, `diagrama`, `grafica_ajuste`, `barrido`), en `--file "ts.pdf 12x6"` de la CLI y en la casilla del visor. Los números menores de 5 son una proporción; `4x4cm` son centímetros.

**Coma o punto**: si no se dice nada, los decimales llevan punto. Con `Ctrl+P` → *Gráficas con coma decimal* llevan coma todas las que exportes desde entonces. En la terminal salen siempre con punto, como en la Hoja.

El archivo mide justo lo pedido, así que en LaTeX se pone sin escalar y la letra queda a su tamaño:

```latex
\begin{figure}[ht]
  \centering
  \includegraphics{g.pdf}
  \caption{Rendimiento según la presión de la caldera.}
\end{figure}
```

Para LaTeX, mejor PDF: es vectorial y los dpi no cuentan. PNG es para Word o para la web.

## Diagramas para LaTeX

Los diagramas de Termodinámica y Psicrometría se exportan con el mismo exportador, sobre fondo blanco:

- **Termodinámica** (T-s, p-h con P logarítmica, P-v log-log y h-s): la campana en gris, la isobara o isoterma de cada estado con su etiqueta y los estados numerados.
- **Psicrometría**: humedad relativa del 10 al 100 %, líneas de h, T húmeda y v constantes en gris claro, el eje W a la derecha como en las cartas de ASHRAE y los estados numerados y unidos por los procesos.

| Desde | Cómo |
|---|---|
| la Hoja | `diagrama(e1, e2, 'p-h')`, `diagrama(a1, a2, a3)`; sin estados, `diagrama('p-h', fluid='R134a')` (la campana sola) o `diagrama('psicro')`, `diagrama(altitude=1500)` (la carta vacía); con `file='ts.pdf'` lo guarda y con `Ctrl+G` lo abre en el visor |
| las pantallas | tecla `e` en Termodinámica o Psicrometría |
| la CLI | `sextant thermo agua P=10bar T=300C --diagram p-h --file ph.pdf`, `sextant psychro T=30 HR=50 --file carta.pdf` (sin `--file`, `--diagram` lo abre en el visor) |

En Termodinámica, un `sat(...)` cuenta como dos estados (líquido y vapor saturados). Mezclar fluidos, referencias o presiones distintas en un mismo diagrama da error. En Psicrometría, `join=False` deja los puntos sin unir.
