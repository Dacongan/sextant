# Chuleta

Lo que más se usa. Se puede imprimir.

## Escribir en la Hoja

| Escribe | Qué hace |
|---|---|
| `P1 = 10 [bar]` | un dato con su unidad |
| `P1 [kPa]` | lo pasa a otra unidad |
| `W = m*(h1 - h2) [kW]` | el resultado, en la unidad que quieras |
| `V = 230 ± 2 [V]` | con incertidumbre (también `+/-`) |
| `T1 = 20 [C]` · `dT = 60 [K]` | una temperatura · un salto de temperatura |
| `"texto"` · `// texto` | comentarios |
| `I = [1, 2, 3] [A]` | una columna de datos |
| `A = [2 1; 1 3]` | una matriz |
| `3+4j` · `rect(230 [V], 30)` | complejos: binómica · módulo y ángulo |
| `2^3` · `sqrt(x)` · `ln(x)` | potencia, raíz y logaritmo natural |
| `sin(30 [deg])` · `acos(0.8) [deg]` | ángulos en grados |

## Teclas

| Tecla | Qué hace |
|---|---|
| `Ctrl+F` | menú de funciones |
| `Tab` | completa un nombre |
| `Ctrl+R` | resuelve la hoja como sistema de ecuaciones |
| `Ctrl+G` | abre la gráfica de la línea |
| `Ctrl+P` | herramientas, tema e idioma |
| `Ctrl+S` · `Ctrl+O` | guardar · abrir |
| `Ctrl+L` | exportar a LaTeX |
| `Esc` · `Ctrl+Q` | volver a la Hoja · salir |

## Resolver con Ctrl+R

| Escribe | Qué hace |
|---|---|
| `W = m*(h1 - h2)` | una ecuación; van en cualquier orden |
| `T2 ~ 300 [C]` | valor inicial |
| `0 <= x2 <= 1` | límites |
| `barrido(P1, 1 [bar], 9 [bar], eta)` | tabla de η para varios valores de P1 |

## Funciones

| Para | Escribe | Más |
|---|---|---|
| Estado de un fluido | `e = estado('Water', P=10 [bar], T=300 [C])`, y `e.h`, `e.s`… | [Termodinámica](termodinamica.md) |
| Saturación | `sat('R134a', T=-10 [C])` | [Termodinámica](termodinamica.md#saturación-una-sola-propiedad) |
| Aire húmedo | `aire(T=30, HR=50)` | [Psicrometría](psicrometria.md) |
| Impedancias en paralelo | `par(10, 5j, -8j)` | [Electricidad](electricidad.md) |
| Potencia compleja | `power(U, I)` | [Electricidad](electricidad.md) |
| Ecuaciones simbólicas | `solve(x^2 - 2*x - 4, x)` | [Sistemas](calculo.md#sistemas) |
| Sistema lineal con pasos | `gauss(A, b)` | [Matrices](calculo.md#matrices) |
| Derivada · integral | `diff(sin(x), x)` · `integral(exp(-x), 0, inf)` | [Cálculo](calculo.md#cálculo) |
| Ecuación diferencial | `edo("y'' + 4*y = 0")` · `rk4(x + y, 0, 1, 0.1, 0.5)` | [EDOs](calculo.md#edos) |
| Laplace | `laplace(exp(-2*t))` | [Laplace](calculo.md#laplace) |
| Recta de mínimos cuadrados | `f = ajuste_lineal(x, y)`, y `f.m`, `f.b` | [Estadística](estadistica.md) |
| Sección de una viga | `s = seccion(rectangulo(12 [cm], 1 [cm]))` | [Secciones](resistencia.md#secciones) |
| Viga | `viga(8 [m], apoyo(0 [m]), apoyo(8 [m]), carga(20 [kN], 4 [m]))` | [Vigas](resistencia.md#vigas) |
| Tensiones en un punto | `mohr(80 [MPa], -20 [MPa], 30 [MPa])` | [Tensiones](resistencia.md#tensiones) |
| Hidrostáticas | `hidrostaticas(Y, hx=10 [m], hz=1 [m])` | [Naval](naval.md) |
| Gráfica | `plot(sin(x), (x, 0, 2*pi))` | [Gráficas](graficas.md) |

El resto está en el [índice de funciones](funciones.md).

## Desde la terminal

| Orden | Qué hace |
|---|---|
| `sextant` · `sextant hoja.sx` | abre la Hoja · abre ese archivo |
| `sextant calc "2+2"` | un resultado al momento |
| `sextant thermo Water P=10bar T=300C` | un estado |
| `sextant units "250 MPa" ksi` | cambia de unidad |
| `sextant solve hoja.sx` | resuelve una hoja |
| `sextant latex hoja.sx` | la exporta a LaTeX |
| `sextant informe hojas/` | valores para citar en tu documento |
| `sextant --help` | ayuda, con ejemplos |
