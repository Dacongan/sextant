# Funciones de la Hoja

Todas las funciones de Sextant se usan escribiéndolas en una línea de la Hoja (o en `sextant calc "…"`). Aquí van por categorías, las mismas del menú `Ctrl+F`, que las escribe por ti.

## Unidades

`convert('kJ/kg', 'Btu/lb')` da el factor para multiplicar, como en EES, y `converttemp('C', 'F', 25)` pasa temperaturas. Ejemplos y lista de unidades en [Unidades](unidades.md#cambiar-de-unidad).

## Termodinámica

`estado`, `agua`, `sat`, `tabla` y `diagrama`: estados y saturación de cualquier fluido de CoolProp, tablas tipo Çengel y diagramas. Ejemplos en [Termodinámica en la Hoja](termodinamica.md#termodinámica-en-la-hoja). Para verlos sobre la campana, la pantalla de Termodinámica.

## Gas ideal

`gas_ideal('aire', T=300, P=1)`: estado de un gas ideal con cp variable, a partir de dos datos. Ejemplos, y cuándo vale, en [Gas ideal](termodinamica.md#gas-ideal).

## Psicrometría

`aire`, `proceso`, `mezcla`, `impulsion`…: estados del aire húmedo y balances de sus procesos. Ejemplos en [Procesos](psicrometria.md#procesos). Para verlos en la carta, la pantalla de Psicrometría.

## Complejos

| Escribe | Resultado |
|---|---|
| `pol(3+4j)` | `(5, 53.13)`: módulo y ángulo en grados |
| `rect(10, -30)` | `8.6603 - 5j  =  10.000 ∠ -30.00°` |
| `par(10, 5j, -8j)` | `6.4 + 4.8j  =  8.0000 ∠ 36.87°` (impedancias en paralelo) |
| `power(230, 5-2j)` | `1150 + 460j  =  1238.6 ∠ 21.80°` (S = V·I*, fasores eficaces) |
| `roots(-8, 3)` | las 3 raíces cúbicas de −8 |

- `conj` (conjugado), `re` e `im` (parte real e imaginaria).
- Los ángulos de `pol` y `rect` van en **grados**.
- `pol`, `rect`, `par`, `power` y `roots` admiten valores con unidad: `rect(230 [V], 30)` da el fasor en V, `pol(Z)` da el módulo en Ω y `power(U, I)` da S en VA. El ángulo que da `pol` es un número en grados.
- En `rect`, el ángulo sin unidad son grados; con unidad, se convierte: `rect(230 [V], 30 [deg])` y `rect(230 [V], 0.5236 [rad])` dan 230 ∠ 30°. `atan` devuelve radianes sin unidad, así que dentro de `rect` lleva `[deg]` detrás: `rect(S, atan(Q/P) [deg])`.

### Electricidad

Las unidades eléctricas van entre corchetes como las demás, y los complejos pueden llevar unidad:

```
U = rect(230, 30) [V]          → (199.19 + 115j  =  230.00 ∠ 30.00°) V
Z = (3 + 4j) [ohm]             → (3 + 4j  =  5.0000 ∠ 53.13°) Ω
I = U/Z                        → (42.302 - 18.07j  =  46.000 ∠ -23.13°) A
S = U*conj(I)                  → (6.348 + 8.464j  =  10.580 ∠ 53.13°) kVA
S = power(U, I)                → (6.348 + 8.464j  =  10.580 ∠ 53.13°) kVA
pol(Z)                         → (5 Ω, 53.13)
P = re(S) [kW]                 → 6.348 kW
Q = im(S) [kVAr]               → 8.464 kVAr
f = 50 [Hz]
C = 100 [uF]                   → 100 µF
Xc = 1/(2*pi*f*C)              → 31.831 Ω
L = 10 [mH]
XL = 2*pi*f*L                  → 3.1416 Ω
```

- **Unidades:** `[V] [kV] [A] [mA] [ohm] [Ω] [kΩ] [S] [mS] [F] [mF] [uF] [µF] [nF] [pF] [H] [mH] [C]`… y para la potencia `[W] [kW] [VA] [kVA] [VAr] [kVAr]` (también `[var]`, `[kvar]`). `[C]` sola es °C; el culombio se escribe `[A·s]` o `[coulomb]`.
- **Simplificación:** un resultado que mezcla unidades eléctricas sale en su unidad con nombre y con prefijo: `V/Ω` → A, `Hz·mH` → Ω, `1/Ω` → S, `V·A` → kVA. Solo cambia cómo se ve. Si pones tú la unidad (`I [mA]`), se respeta.
- **W, VA y VAr** son la misma magnitud para Pint: no avisa si sumas P con Q. `U*conj(I)` sale en VA; la parte real y la imaginaria se pasan a W y VAr con un corchete al final, como arriba.
- **Ojo con el corchete al final:** `q = C*230 [V]` pide pasar `C*230` a voltios (error). Escribe `q = C*(230 [V])` o define antes `U = 230 [V]`.

## Trifásica

`trifasica` resuelve una carga en estrella o en triángulo, equilibrada o no, con sus tres fases. Da las tensiones, las corrientes y las potencias como fasores, y los pasos para llegar a ellas.

| Escribe | Qué es |
|---|---|
| `trifasica(400 [V], 8+6j [ohm])` | estrella equilibrada, sin neutro |
| `trifasica(400 [V], [Z_R, Z_S, Z_T])` | estrella desequilibrada, sin neutro |
| `trifasica(400 [V], [Z_R, Z_S, Z_T], neutro=0 [ohm])` | con neutro ideal, o con su impedancia: `neutro=0.5 [ohm]` |
| `trifasica(400 [V], [Z_RS, Z_ST, Z_TR], carga='triangulo')` | en triángulo |
| `trifasica(400 [V], Z, linea=0.2+0.4j [ohm])` | con la impedancia de cada hilo de la línea |
| `trifasica(230 [V], Z, tension='fase')` | la tensión que se da es la de fase |
| `trifasica(400 [V], Z, secuencia='inversa', origen='RS')` | secuencia TSR, con U_RS a 0° |

Si no se dice otra cosa, la tensión es la de línea, la secuencia es la directa (RST) y **U_ST está a 0°**. El resultado empieza siempre por lo que ha supuesto. Las impedancias sin unidad van en ohmios, y dentro de una llamada `8+6j [ohm]` es un solo valor.

```
Z_R = 10 [ohm]
Z_S = 8 + 6j [ohm]
Z_T = 5 - 5j [ohm]
c = trifasica(400 [V], [Z_R, Z_S, Z_T])      → S = 18.417 kVA · cos φ = 0.999 (c)
c.IR                                         → 33.541 ∠ 87.83° A
c.UNN                                        → 104.99 ∠ 83.06° V
```

### Qué es cada tensión

Una sola regla: **U_XY = V_X − V_Y**. Las letras sin prima son del lado de la red, y las que llevan prima, del lado de la carga:

```
N ── U_RN ── R ── Z_L ── R' ── Z_R ── N'
```

En la Hoja, la prima se escribe con una `p`.

| En la Hoja | Es |
|---|---|
| `c.URN`, `c.USN`, `c.UTN` | tensiones de fase de la red |
| `c.URS`, `c.UST`, `c.UTR` | tensiones de línea de la red |
| `c.URNp`, `c.USNp`, `c.UTNp` | U_R'N', U_S'N' y U_T'N': la tensión en cada impedancia de la estrella |
| `c.URSp`, `c.USTp`, `c.UTRp` | U_R'S', U_S'T' y U_T'R': tensiones de línea en la carga |
| `c.UNN` | **U_NN' = V_N − V_N'**: la del neutro de la red respecto al de la carga |
| `c.IR`, `c.IS`, `c.IT`, `c.IN` | corrientes de línea, de la red a la carga, y la del neutro, de vuelta |
| `c.IRS`, `c.IST`, `c.ITR` | corrientes del triángulo; I_RS va de R a S, e I_R = I_RS − I_TR |
| `c.SR`… o `c.SRS`… | potencia de cada impedancia, S = U·I* |
| `c.S`, `c.P`, `c.Q`, `c.fp` | totales de la carga |
| `c.Sg`, `c.Pg`, `c.Qg` | lo que da la red: la carga, la línea y el neutro |

- **El neutro de la carga respecto al de la red es U_N'N, con el signo contrario.** En el ejemplo, U_NN' = 104.99 ∠ 83.06° V y U_N'N = 104.99 ∠ −96.94° V. La pantalla enseña las dos. En cada fase, U_R'N' = U_RN + U_NN' si la línea es ideal.
- Hay apuntes que ponen la prima al neutro del alternador y no al de la carga. Antes de comparar, mira a cuál se la ponen.
- Los valores son eficaces. Q es positiva si la carga es inductiva, y el cos φ lleva (i) si es inductivo o (c) si es capacitivo.
- **Dos cargas en paralelo**, con la línea ideal: una llamada para cada una y se suman los fasores, `c1.IR + c2.IR` y `c1.S + c2.S`. Con impedancia de línea no vale, porque cada carga cambia la tensión de la otra.
- Las tres fases se resuelven siempre con el mismo resolvedor que los [circuitos](circuitos.md#resolver), que comprueba la solución y el balance de potencias. Hay un circuito de ejemplo ya dibujado, [`trifasica.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/trifasica.sxc).
- En LaTeX salen los pasos y una tabla con cada fase.

### Corregir el cos φ

`compensar` da los tres condensadores iguales que llevan la carga al cos φ que se pide, en triángulo y en estrella:

```
M = trifasica(400 [V], 24+18j [ohm], carga='triangulo', linea=0.2+0.4j [ohm])
b = compensar(M, 0.95, 50 [Hz])              → C_Δ = 35.762 µF · C_λ = 107.29 µF · cos φ = 0.95 (i)
b = compensar(20 [kW], 0.95, 50 [Hz], tension=400 [V], desde=0.7)
```

- Se parte de una carga ya calculada, o de su potencia activa, su tensión de línea y el cos φ que tiene ahora (inductivo).
- Después **se vuelve a resolver el circuito con los condensadores puestos**, junto a la carga. El cos φ que se enseña es el de esa solución: `b.antes` y `b.despues` son los dos circuitos, con todo lo de la tabla de arriba. `b.CD` y `b.CY` son las capacidades de cada condensador, y `b.Qc`, la reactiva de los tres.
- El cos φ que se pide es inductivo. Con `caracter='c'`, capacitivo.
- Avisa si la instalación pasa a ser capacitiva y si la carga es desequilibrada: tres condensadores iguales corrigen el cos φ del conjunto, no el de cada fase.
- Si la carga es desequilibrada y la línea no es ideal, los condensadores cambian la tensión de cada fase. Entonces el cos φ no queda justo en lo pedido, y lo dice.

## Sistemas

| Escribe | Resultado |
|---|---|
| `linear([[2,1],[1,-1]], [3,0])` | `[1, 1]` (sistema A·x = b; admite complejos) |
| `solve([x+y-3, x-y-1], [x, y])` | `{x: 2, y: 1}` |
| `nsolve(cos(x)-x, x, 1)` | solución numérica desde x = 1 |

### Matrices

Las matrices se escriben como en MATLAB: `;` separa filas y un espacio o una coma separan elementos.

| Escribe | Resultado |
|---|---|
| `A = [2 1 -1; -3 -1 2; -2 1 2]` | matriz 3×3, con fracciones exactas |
| `gauss(A, [8; -11; -3])` | `x = (2, 3, -1)`: operaciones de filas paso a paso hasta la forma escalonada reducida, rangos (Rouché-Frobenius) y comparación con NumPy |
| `gauss(A)` | solo la forma escalonada reducida |
| `det(A)`, `inv(A)`, `rango(A)` | determinante, inversa y rango |
| `autovalores([2 1; 1 2])` | tabla de autovalores, multiplicidad y autovectores |
| `A*B`, `A.T`, `A[0, 1]` | producto de matrices, traspuesta y elemento (los índices empiezan en 0) |

- `[1 -2]` son dos elementos y `[1 - 2]` uno, como en MATLAB. Un corchete solo con comas (`[1, 2, 3]`) sigue siendo una lista.
- La unidad va detrás de la matriz y es la misma para todos los elementos: `F = [10; 20] [kN]` o `F [kN] = [10; 20]`. Con `K = [2 1; 1 3] [kN/m]`, `K**-1*F` sale en m, `F [N]` cambia de unidad y `F[0]` es 10 kN. Detrás de una lista (`[1, 2] [m]`), la unidad se pone a cada elemento.
- Con `F = [10; 20] [kN]` y esa `K`, `linear(K, F)` y `gauss(K, F)` dan x en m, `inv(K)` sale en m/kN, `det(K)` en kN²/m² y `autovalores(K)` en kN/m. Los pasos de `gauss` van solo con los números; debajo de la matriz se dice en qué unidad está cada cosa.
- `K.inv()`, `K.det()`, `K.pinv()`, `K.adjugate()`, `K.norm()`, `K.row(0)`, `K.col(0)` y `K.H` también conservan la unidad. Los demás métodos de SymPy (`K.eigenvals()`, `K.cofactor(0, 0)`, `K.applyfunc(...)`, `K.LUdecomposition()`…) dan solo los números; para los autovalores, usa `autovalores(K)`. Las matrices de temperaturas van en K, no en °C.
- Si el sistema es indeterminado, `gauss` da la solución general con parámetros t₁, t₂…; si es incompatible, lo dice.

## Cálculo

| Escribe | Resultado |
|---|---|
| `diff(sin(x)*x, x)` | `x⋅cos(x) + sin(x)` |
| `integrate(x^2*exp(-x), (x, 0, oo))` | `2` |
| `primitiva(1/x)` | `log(x)` |
| `derivada(x^3, n=2)` | `6⋅x` |
| `limite(sin(x)/x, 0)` | `1` (`side="+"` o `"-"` para los laterales) |
| `integral(exp(-x), 0, inf)` | `1` (si no hay primitiva, la calcula con `quad` y avisa) |
| `trapecios(x^2, 0, 1, n=4)` | la tabla xᵢ, f(xᵢ), multiplicador y producto, comparada con `quad` |
| `simpson([1, 2, 3], h=0.5)` | Simpson 1/3 con valores tabulados (`simpson38` para el 3/8) |

Vale `inf` como extremo de una integral, igual que `oo`.

## EDOs

| Escribe | Resultado |
|---|---|
| `edo("y'' + 4*y = 0", "y(0)=1, y'(0)=0")` | `y(x) = cos(2⋅x)` |
| `rk4(x + y, 0, 1, 0.1, 0.5)` | y' = x + y con y(0) = 1, paso 0.1 hasta x = 0.5: tabla con k₁…k₄ y error |
| `rk4_sis("y' = z, z' = -4*y", 0, [1, 0], 0.1, 1)` | sistema de EDOs: tabla con los k de cada incógnita en cada paso |
| `rk4_sis("y'' + 4*y = 0", 0, [1, 0], 0.1, 1)` | la pasa a sistema (y1 = y, y2 = y') y la resuelve igual |

Los métodos de EDOs tienen todos la misma forma, `método(f, x0, y0, h, xf)`: `euler` (o `euler_exp`), `euler_imp`, `heun`, `rk2` (o `punto_medio`) y `rk4`. Para sistemas, `método("ecuaciones", x0, [y0, …], h, xf)`: `euler_sis`, `euler_imp_sis` y `rk4_sis`. Las ecuaciones van entre comillas, separadas por comas; la solución exacta solo se busca si el sistema es lineal de coeficientes constantes.

## Laplace

| Escribe | Resultado |
|---|---|
| `F = laplace(exp(-2*t)*sin(3*t))` | `F(s) = 3/(s² + 4·s + 13)`, con la propiedad que se aplica a cada sumando y dónde converge |
| `f = laplace_inversa((s + 3)/((s + 1)*(s + 2)^2))` | `f(t) = -t·exp(-2·t) + 2·exp(-t) - 2·exp(-2·t)`, con sus fracciones simples |
| `laplace("(t - 1)*u(t - 1) + 3*delta(t)")` | entre comillas valen el escalón `u` y el impulso `delta` |
| `laplace("exp(-a*t)*cos(w*t)")` | entre comillas valen también parámetros con letra; se suponen positivos |
| `laplace_inversa("exp(-2*s)/(s^2 + 1)")` | con un retardo: `sin(t - 2)·u(t - 2)` |

- `F.F` y `f.f` son la función, para seguir con ella: `laplace_inversa(F.F/s)`, `plot(f.f, (t, 0, 5))`.
- La función es de `t`, y su transformada, de `s`. Van sin unidades.
- La inversa admite cocientes de polinomios, también con retardos. Antes de enseñarla se comprueba que su transformada vuelve a dar F(s).
- Si el denominador no tiene raíces exactas, se hallan con decimales.
- En LaTeX salen también los pasos.

## Estadística

Distribuciones (normal, t, χ² y F y sus inversas; binomial, Poisson y exponencial), estadística descriptiva, intervalos de confianza, contrastes de hipótesis y ajustes por mínimos cuadrados. Los intervalos y contrastes aceptan los datos o solo su resumen (media, s, n).

| Escribe | Resultado |
|---|---|
| `normal(1.96)` | `P(Z ≤ 1.96) = 0.975`, la cola derecha, dos colas y la densidad (`mu=`, `sigma=` para otra normal) |
| `zq(0.975)`, `tq(0.975, 10)` | `1.96`, `2.2281`: el valor con P(X ≤ q) = p (también `chi2q` y `fq`) |
| `t_student(2, 5)`, `chi2(3, 4)`, `f_snedecor(2, 3, 4)` | probabilidades de la t, la χ² y la F |
| `binomial(2, 5, 0.3)` | `P(X = 2) = 0.3087`, P(X ≤ 2) sumando a sumando, las colas, la media y la varianza (k, n, p) |
| `poisson(3, 2.5)` | lo mismo con una Poisson de media 2.5 |
| `exponencial(1.5, 2)` | P(X > 1.5), P(X ≤ 1.5) y la densidad con tasa λ = 2 (media 0.5) |
| `media(R)`, `desviacion(R)` | la media y la desviación típica muestral (n − 1) de una columna, con su unidad y su ± |
| `describir([4.1, 3.9, 4.3, 4.0])` | n, media, s, s², error típico, cuartiles, mínimo y máximo |
| `ic_media(datos)` o `ic_media(mean=4.1, s=0.2, n=10)` | intervalo de confianza de la media (z si das `sigma=`, si no t); también `ic_proporcion` e `ic_varianza` |
| `contraste_media(datos, mu0=4, alt='>')` | estadístico, p-valor, región crítica y si se rechaza H₀ (`alpha=0.05`) |
| `contraste_proporcion`, `contraste_varianza`, `contraste_medias`, `contraste_varianzas` | los demás contrastes (`equal_var=False` para Welch) |
| `anova([5.1, 4.9, 5.3], [5.6, 5.8, 5.5], [5.0, 5.2, 4.8])` | ANOVA de un factor: medias, sumas de cuadrados, F, p-valor y si se rechaza que todas las medias sean iguales (`alpha=0.05`) |
| `ajuste_lineal([1 2.1; 2 3.9; 3 6.2; 4 7.8])` | `y = 1.94*x + 0.15`, m y b ± error típico, intervalos, r y r² |
| `ajuste_pol(x, y, degree=2)` | polinomio de mínimos cuadrados |
| `ajuste_exp(x, y)`, `ajuste_pot(x, y)` | y = a·e^(b·x) e y = a·x^b, linealizando ln y |
| `ajuste('a*exp(-b*x) + c', x, y, p0=[4, 1, 1])` | cualquier modelo, con `curve_fit` |
| `ajuste_lineal(I, V, ponderado=True)` | pondera con 1/u², con la incertidumbre de cada lectura de y (vale en todos los ajustes) |
| `f.m`, `f.se_m` | la pendiente de `f = ajuste_lineal(I, V)` y su error típico, con su unidad (`f.b`, `f.a0`…) |
| `grafica_ajuste(f, file='ajuste.pdf')` | puntos con sus barras y curva del ajuste; `Ctrl+G` la abre en el visor |
| `tabla_datos(V, I, R)` | la tabla de los datos, con unidades y ± (`cifras=2` para enseñar 2 cifras) |
| `d = columnas('datos.csv')` | lee las columnas de un CSV: `d.t`, `d.T`… según la cabecera, o `d.c0`, `d.c1`… |

- Los datos van como lista (`[1, 2, 3]`), fila (`[1 2 3]`) o columna (`[1; 2; 3]`). En los ajustes se puede pegar una matriz de dos columnas, x e y.
- **Las columnas con unidad** (`[1.02, 2.05] [V]`) valen en los ajustes, y cada parámetro sale con la suya. Ver [Columnas de datos](hoja.md#columnas-de-datos).
- **El error típico sale de la dispersión** de los puntos alrededor de la curva, también al ponderar. Lo que resulta de propagar los ± de los datos es otra cosa, y va aparte, en la columna «± de las barras».
- **El ± de `f.m` es el mayor de los dos**, y un aviso dice cuál y cuánto vale el otro. No se suman, porque la dispersión ya incluye el error de cada lectura. Si gana la dispersión, cuenta como un dato más, «f (dispersión)», en todo lo que calcules después, y mueve a la vez todos los parámetros del ajuste: en `f.m*x + f.b` sus errores se compensan como deben. Si los datos no llevan ±, `f.m` lleva el error típico.
- **Con tantos puntos como parámetros** (una recta con dos) no hay error típico: `f.m` lleva el de las barras. Sin ±, ese ajuste da un error.
- **Sin `ponderado=True`, las barras de error no cambian el ajuste.** Al ponderar cuenta solo la incertidumbre de cada lectura de y: ni la de x ni la de `comun(...)`. El resultado dice siempre cuál se ha usado. Con pesos, en lugar de s sale χ²/ν, que debería estar cerca de 1 si las incertidumbres son realistas.
- `alt` es `'two-sided' (o `'≠'`), `'<'` o `'>'`; `conf=0.99` cambia el nivel de confianza.
- Los datos de `anova` siguen una normal, son independientes y con la misma varianza en todos los grupos: Sextant no lo comprueba.
- Los pasos de `binomial`, `poisson`, `exponencial` y `anova` salen también en LaTeX.
- `columnas` acepta `,`, `;` o tabulador como separador; con `;` o tabulador, la coma decimal.
- Si a una columna le faltan celdas en medio, avisa de qué filas son y en su sitio sale «—», para que cada dato siga en su fila. Las cuentas fila a fila dejan ahí el hueco, y `media` o `desviacion` dicen qué filas faltan en lugar de dar un número a medias. Los ajustes y sus gráficas usan solo las filas completas, y dicen cuántas quedan fuera. Una columna puede ser más corta por el final.

## Naval

Hidrostática con datos tabulados, como en Teoría del Buque: flotación, volumen de carena por cuadernas o por flotaciones, e hidrostáticas completas desde la cartilla de semimangas. Cada resultado trae la tabla de multiplicadores, productos y sumas de la regla elegida (Simpson 1/3, Simpson 3/8 o trapecios). La cartilla se pega como una matriz: `[0 0.9 1.2; 0 2.4 3.0; …]`.

```
"Cartilla: filas = cuadernas (de popa a proa), columnas = flotaciones (desde la quilla)"
Y = [0 0.9 1.2; 0 2.4 3.0; 0 3.0 3.6; 0 2.6 3.2; 0 1.0 1.4]
r = hidrostaticas(Y, hx=10 [m], hz=1 [m])      ∇ = 324.89 m³, Δ = 333.01 t, KB = 1.2367 m, KM_T = 3.5407 m  (Simpson 1/3)
r.kb                                           1.2367 m
```

| Escribe | Resultado |
|---|---|
| `flotacion([0 3 4 3 0], 10 [m])` | área de flotación A_F, centro de flotación XF e inercias I_T e I_L, con la tabla de Simpson |
| `carena_cuadernas([0 8 12 9 0], 10 [m])` | volumen de carena ∇ y LCB con las áreas de las cuadernas (curva de áreas) |
| `carena_flotaciones([0 186 231], 1 [m])` | volumen de carena ∇, KB y calado con las áreas de las flotaciones |
| `hidrostaticas(Y, hx=10 [m], hz=1 [m])` | todo lo anterior desde la cartilla, más Δ, BM, KM y TPC (`rho=1.025` en t/m³) |
| `estabilidad(r, kg=4.6 [m], heel=5)` | estabilidad inicial con las hidrostáticas `r`: GM, brazo GZ y momento adrizante para esa escora en grados (+ a estribor) |
| `curva_gz(Y, hx=8 [m], hz=1.5 [m], T=6 [m], kg=6.2 [m])` | curva GZ de 0° a 90°: GZ máximo, ángulo de anulación, áreas bajo la curva y criterios de la OMI |
| `diagrama_gz(G, file='gz.pdf')` | gráfica de la curva `G`, exportable a PDF, SVG o PNG |

- `rule='simpson'` (Simpson 1/3, por defecto), `rule='3/8'` o `rule='trapecios'`. Si el número de intervalos no vale para la regla, el error dice en qué cuaderna o flotación falla.
- `estabilidad` usa GZ = GM·sen φ, que solo vale para escoras pequeñas: por encima de 10° sale un aviso. Para escoras grandes está [`curva_gz`](#curva-gz-a-grandes-ángulos).
- `sextant naval` abre todo esto en una pantalla propia, con el [casco en 3D](interfaz.md#ingeniería-naval).
- x se mide desde la perpendicular de popa (la primera cuaderna está en `x0`, por defecto 0) y z desde la quilla (`z0`). La maestra es el centro de las cuadernas y las distancias a ella son positivas hacia proa.
- Semimangas y áreas van en m y m²; los pasos aceptan unidades (`10 [m]`, `200 [cm]`) o un número en metros.

### Curva GZ a grandes ángulos

```
G = curva_gz(Y, hx=8 [m], hz=1.5 [m], T=6 [m], kg=6.2 [m])
G.gz_max                                       0.51871 m
G.vanish                                       56.987 deg
diagrama_gz(G)                                 ▸ gráfica 2D
```

La cartilla `Y` tiene que llegar **hasta la cubierta**, con filas para las cuadernas y columnas para las flotaciones desde la quilla. El calado `T` va aparte y puede ser cualquiera por debajo de la última flotación. La hoja [`estabilidad.sx`](https://github.com/Dacongan/sextant/blob/main/examples/estabilidad.sx) trae el ejemplo completo.

Para cada escora se busca la flotación inclinada que mantiene el desplazamiento, y GZ = y_B·cos φ + (z_B − KG)·sen φ. Los datos del resultado son `gm`, `gz_max`, `heel_max` (la escora del máximo), `vanish` (ángulo de anulación), `loll` (escora de equilibrio si GM < 0), `deck` (escora a la que se moja la cubierta), `area30`, `area40`, `area30_40` y `area_total` (hasta la anulación).

- **La última flotación de la cartilla se toma como cubierta**, estanca y sin arrufo. El resultado avisa de la escora a la que se moja: desde ahí, la curva solo vale si de verdad es la cubierta. No cuentan las superestructuras.
- El barco no cambia de trimado al escorar.
- Entre flotaciones, el costado sigue una curva suave que pasa por todos los puntos de la cartilla. Por eso el volumen y el GM pueden diferir un poco de los de `hidrostaticas`, que integra también en altura con la regla elegida.
- Los criterios son los generales del [Código IS 2008 de la OMI, resolución MSC.267(85), parte A, 2.2](<https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.267(85).pdf>). **Sextant no conoce el ángulo de inundación**: si es menor de 40°, las áreas de 0° a 40° y de 30° a 40° se cuentan solo hasta él, y un criterio que aquí cumple puede no cumplir. Tampoco entra el criterio meteorológico. El KG tiene que llevar ya la corrección por superficies libres. Es una comprobación orientativa: no sustituye al estudio de estabilidad del buque.

## Secciones

`seccion` calcula la sección de una viga a partir de sus piezas. Da el área, el centroide, las inercias, los módulos resistentes y los radios de giro, la dibuja con sus ejes y enseña la tabla de Steiner.

```
s = seccion(rectangulo(12 [cm], 1 [cm]), rectangulo(0.5 [cm], 19 [cm]))

sección de 2 piezas · A = 21.5 cm² · I_z = 817.02 cm⁴
A    21.5 cm²                          y
y_c  4.9186 cm desde arriba            │
I_z  817.02 cm⁴                 ⠛⠛⠛⠛⠛⠛⢻⡟⠛⠛⠛⠛⠛⠛
I_y  144.2 cm⁴                        ⢸⡇
W₁   166.11 cm³ (arriba)      ────────⢸●──────── z
W₂   54.174 cm³ (abajo)               ⢸⡇
…
pieza                          A [cm²]  y [cm]  I propio [cm⁴]  d_y [cm]  A·d_y² [cm⁴]
1      rectángulo 12 × 1 cm         12     0.5               1   -4.4186        234.29
2      rectángulo 0.5 × 19 cm      9.5    10.5          285.79    5.5814        295.94
Σ                                 21.5                  286.79                  530.23
y_c = ΣA·y / ΣA = 105.75 / 21.5 = 4.9186 cm
I_z = Σ(I propio + A·d_y²) = 286.79 + 530.23 = 817.02 cm⁴
```

| Escribe | Pieza |
|---|---|
| `rectangulo(12 [cm], 1 [cm])` | base y altura |
| `circulo(10 [cm])` · `tubo(10 [cm], 5 [mm])` | diámetro · diámetro exterior y espesor |
| `triangulo(6 [cm], 9 [cm])` | isósceles, con la base abajo |
| `poligono([0 0; 5 0; 0 8] [cm])` | sus esquinas en orden, una por fila: x hacia la derecha e y hacia abajo |
| `perfil_I(300 [mm], 150 [mm], 7.1 [mm], 10.7 [mm], 15 [mm])` | doble T: canto h, ancho b, alma tw, alas tf y radio de acuerdo r (sin él, 0) |
| `perfil_U(180 [mm], 70 [mm], 8 [mm], 11 [mm], 11 [mm])` | U puesta como la letra, con las alas hacia arriba: h es el largo del alma y b, el de las alas |
| `perfil('IPE 300')` | un perfil de [tu CSV](#tus-perfiles) |

**Dónde va cada pieza.** Van centradas y de arriba abajo: cada una sube hasta tocar lo que tiene encima. Así, un UPN con las alas hacia abajo se apoya por el alma en el IPN, y no por la punta de las alas:

```
c = seccion(perfil_U(180 [mm], 70 [mm], 8 [mm], 11 [mm], 11 [mm], giro=180), perfil_I(300 [mm], 125 [mm], 10.8 [mm], 16.2 [mm]))
```

- `x=` e `y=` ponen el **centroide** de la pieza donde quieras: x desde el eje central, positiva hacia la derecha, e y desde arriba.
- `giro=` la gira en grados, en sentido antihorario.
- `hueco=True` quita material. Un hueco necesita su `y`: `rectangulo(16 [cm], 26 [cm], y=15 [cm], hueco=True)`.
- Si dos piezas se pisan o un hueco se sale del material, da un error y dice a qué altura.

**Qué da.** `s.A`, `s.yc`, `s.xc`, `s.h`, `s.Iz`, `s.Iy`, `s.Izy`, `s.W1`, `s.W2`, `s.iz`, `s.iy`, `s.I1`, `s.I2` y `s.theta`.

- **y_c se mide desde arriba.** I_z es la inercia respecto al eje horizontal que pasa por el centroide, e I_y, respecto al vertical.
- W₁ = I_z/y_c es el de la fibra de arriba, y W₂, el de la de abajo.
- El signo de I_zy es con z hacia la derecha e y hacia arriba. θ va del eje z al eje de I₁, la inercia mayor, en sentido antihorario. Si I_zy no es 0, avisa: σ = M·y/I_z no vale tal cual.
- Los números salen en la unidad de la primera pieza, con una potencia de 10 si son muy grandes: `140.15·10⁶ mm⁴`.

### El momento estático Q

`s.Q(y)` da el momento estático de la parte que queda **por encima** de esa altura, medida desde arriba, y el ancho b en esa fibra. Sin altura, en el eje neutro, donde es máximo.

```
V = 10 [kN]
q = s.Q()                          Q = 56.862 cm³ · b = 0.5 cm
tau = V*q.Q/(s.Iz*q.b) [MPa]       13.919 MPa
ala = s.Q(1 [cm])                  Q = 53.023 cm³ · b = 12 cm justo encima y 0.5 cm justo debajo
V*ala.Q/(s.Iz*ala.b) [MPa]         [0.54082 MPa, 12.98 MPa]
```

Donde el ancho cambia de golpe, `b` lleva los dos, el de encima y el de debajo, y la tensión sale también dos veces. Por separado son `ala.b1` y `ala.b2`. `q.A` es el área de la parte de encima y `q.y`, la distancia de su centroide al eje neutro.

### Tus perfiles

Sextant no trae tablas de perfiles: calcula cada uno con sus medidas y sus radios de acuerdo. Si usas siempre los mismos, apúntalos en un CSV tuyo, `perfiles.csv`, en la carpeta `.config/sextant` de tu usuario. Se queda en tu ordenador. Las medidas van en mm y el tipo es `I` (también para los HE) o `U`:

```
nombre,tipo,h,b,tw,tf,r
IPE 300,I,300,150,7.1,10.7,15
```

- `perfil('IPE 300')` o `perfil('ipe300')`, da igual. Valen `;` como separador y la coma decimal.
- Otro archivo: `perfil('IPE 300', file='mis_perfiles.csv')`. Una hoja con `perfil` necesita ese CSV: si la compartes, pasa también el archivo o escribe las medidas.

**Ojo con los IPN y los UPN: sus alas son inclinadas.** `perfil_I` y `perfil_U` tienen las alas de espesor constante, como los IPE y los HE. Las de los IPN y los UPN se afinan hacia la punta, y con sus medidas nominales el resultado sale **por encima del real**. En el IPN 300 y en los UPN 180, 200 y 300, frente al prontuario de Ensidesa: el área, un 2 %; I_z, un 3 %; e **I_y, entre un 15 y un 18 %**. Para comprobar una pieza en el eje débil, o su pandeo, usa el I_y de la tabla del fabricante. Sextant lo avisa con ⚠ en la línea: siempre en los perfiles que se llaman IPN o UPN, y también cuando no puede saberlo, es decir, en `perfil_I` y `perfil_U` con radio de acuerdo y en los perfiles de tu CSV con otro nombre. En los IPE, HE, HL, HD, HP y UPE, y en los que no llevan radio, no hay aviso.

En LaTeX (`Ctrl+L`), una sección sale dibujada a escala con TikZ, con sus cotas, la tabla de Steiner y las cuentas. El preámbulo necesita entonces también `tikz`. La hoja [`viga_armada.sx`](https://github.com/Dacongan/sextant/blob/main/examples/viga_armada.sx) comprueba una viga de tres chapas.

## Vigas

`viga` resuelve una viga recta con sus vínculos y sus cargas, también si es hiperestática. Da las reacciones y las leyes de N, V y M por tramos. Con la [sección](#secciones) da además σ, τ y el flujo rasante, y con E, los giros y la flecha.

```
v = viga(8 [m], empotrado(0 [m]), apoyo(8 [m]), repartida(5 [kN/m]), carga(20 [kN], 4 [m]))

viga de 8 m, hiperestática de grado 1 · M máx = −70 kN·m en A
R_A      38.75 kN  hacia arriba
M_A      −70 kN·m  tracciona arriba; el empotramiento hace un momento antihorario
R_B      21.25 kN  hacia arriba
M máx +  45 kN·m   en x = 4 m, tracciona abajo
M máx −  −70 kN·m  en A, tracciona arriba
V máx    38.75 kN  en A
…
3. Compatibilidad: con los vínculos puestos, esos puntos no se mueven
   flecha en B: 3626.7 − 170.67·R_B = 0  → R_B = 21.25 kN
```

Primero va la longitud y, detrás, los vínculos y las cargas en cualquier orden. x se mide desde el extremo izquierdo.

| Escribe | Qué es |
|---|---|
| `apoyo(8 [m])` | apoyo. El primero es fijo y los demás, deslizantes; si hay un empotramiento, todos deslizantes. `fijo=True` lo cambia |
| `empotrado(0 [m])` | empotramiento, en un extremo |
| `rotula(4 [m])` | rótula intermedia: ahí M vale 0 |
| `carga(20 [kN], 4 [m])` | fuerza hacia abajo. Con `angulo=30`, inclinada 30° desde la vertical: empuja hacia abajo y hacia la derecha |
| `repartida(5 [kN/m])` · `repartida(5 [kN/m], 2 [m], 6 [m])` | carga repartida hacia abajo, en toda la viga o de un punto a otro |
| `repartida(0 [kN/m], 0 [m], 6 [m], 12 [kN/m])` | triangular o trapecial: del primer valor al último |
| `momento(12 [kN*m], 3 [m])` | momento aplicado, en sentido horario |

Los apoyos se llaman A, B, C… de izquierda a derecha. Una carga negativa va en el sentido contrario.

**Qué da.** `v.RA`, `v.HA` y `v.MA` (y las de los demás apoyos); `v.Mmax` y `v.xMmax`, y lo mismo con V y N; `v.M(3 [m])`, `v.V(3 [m])` y `v.N(3 [m])` en cualquier punto. Donde la ley salta, salen los dos valores, el de la izquierda y el de la derecha.

- Con `seccion=s`: `v.sigma` y `v.tau`, los valores máximos; `v.sigma_t` y `v.sigma_c`, la mayor tracción y la mayor compresión, y `v.f`, el flujo rasante en la unión entre piezas. También `v.sigma_vm`, la mayor tensión de Von Mises, que en la tabla sale como «σ_VM máx» con su punto, y [`v.mohr(x, y)`](#en-una-viga), el estado de un punto.
- Con `E=210 [GPa]`: `v.flecha` y `v.xflecha`, `v.v(3 [m])` y `v.giro(0 [m])`, en radianes.
- Con `sigma_e=275 [MPa]`: `v.eta`, la seguridad frente al límite elástico, y `v.W`, el módulo resistente que hace falta. Con `gamma_M=1.05` dice también si cumple.

**Los signos**

- V es positivo si la fuerza sube en la cara izquierda del corte. M es positivo si tracciona la fibra de abajo, y N, si es de tracción.
- `v.MA` es el flector en el empotramiento, con su signo.
- v es positiva hacia arriba y el giro, en sentido antihorario: EI·v″ = M. La flecha de una viga cargada sale así negativa. En la tabla va siempre con palabras: «1.9774 mm hacia abajo».

**Los pasos.** Primero el equilibrio, luego las leyes y después las tensiones, los giros y la flecha. Si la viga es hiperestática, se quitan los vínculos que sobran, se calcula lo que se mueve cada punto con cada carga (superposición) y se plantea la compatibilidad. El grado cuenta también los vínculos horizontales, como en clase: una biempotrada es de grado 3, uno en horizontal.

<img src="capturas/viga.svg" alt="Diagramas de V, M y la deformada de la viga de vigas.sx en el visor" width="100%">

**Los diagramas.** `plot(v)` dibuja V, M y, si los hay, N y la deformada, uno debajo de otro y con los valores en los puntos importantes. **El flector positivo se dibuja hacia abajo**, en el lado de la fibra traccionada. `plot(v, file='viga.pdf')` los exporta.

**Con incógnitas.** Una carga, una distancia o una medida de la sección pueden ser desconocidas, y `Ctrl+R` las halla:

```
s = seccion(rectangulo(b, 2*b))
v = viga(6 [m], apoyo(0 [m]), apoyo(6 [m]), carga(20 [kN], 3 [m]), seccion=s)
v.sigma = 10 [MPa]
b ~ 150 [mm]                       b = 165.1 mm
```

**En LaTeX** (`Ctrl+L`) salen la viga dibujada, los valores y los pasos. Si tienes el paquete de macros `resistencia_macros.sty`, junto al `.tex` o instalado, la viga sale con sus símbolos, y debajo los diagramas con `\ley`. LaTeX lo decide al compilar: sin él, sale la viga en TikZ.

**Lo que no calcula**: la flecha por cortante, el pandeo (para una barra comprimida, [`pandeo`](#pandeo)), la torsión, los apoyos elásticos ni los asientos. La sección y E son las mismas en toda la viga. Si falta un vínculo o la viga es un mecanismo, lo dice y no da números.

La hoja [`vigas.sx`](https://github.com/Dacongan/sextant/blob/main/examples/vigas.sx) resuelve una viga hiperestática y la misma con una rótula.

## Tensiones

`mohr` estudia un punto con tensión plana. Da las tensiones principales y su dirección, la τ máxima, Von Mises y Tresca, con los pasos. Dibuja el círculo de Mohr y, al lado, el cuadradito como está y girado.

```
m = mohr(80 [MPa], -20 [MPa], 30 [MPa], sigma_e=275 [MPa], gamma_M=1.05)

σ₁                 88.31 MPa   a 15.48° del eje x
σ₂                 −28.31 MPa  a −74.52° del eje x
τ máx en el plano  58.31 MPa   a −29.52° y 60.48° del eje x
τ máx absoluta     58.31 MPa   la misma
σ_VM               105.36 MPa  Von Mises
σ_Tresca           116.62 MPa  Tresca: 2·τ máx absoluta
η_VM               2.6102      σ_e = 275 MPa y γ_M = 1.05: cumple
…
```

Los datos son σ_x, σ_y y τ_xy. Los que no se escriben valen 0: `mohr(125 [MPa])` es tracción simple.

**Qué da.** `m.sigma1`, `m.sigma2`, `m.theta`, `m.tau_plano`, `m.tau_max`, `m.sigma_vm` y `m.sigma_tresca`. Con `sigma_e`, también `m.eta_vm` y `m.eta_tresca`, y con `gamma_M` dice si cumple. `m.plano(25)` da σ y τ en el plano girado 25°.

**Los signos**

- σ es positiva a tracción. **τ_xy es positiva si sube en la cara derecha.**
- Los ángulos se miden desde el eje x, en sentido antihorario.
- En el círculo, τ va hacia arriba si tiende a girar la pieza en sentido horario. Así, girar φ en la pieza es girar 2φ en el círculo, **en el mismo sentido**. X es la cara derecha e Y, la de arriba.
- Por eso `m.plano(0).tau` sale con el signo contrario a τ_xy: una τ_xy que sube por la derecha gira la pieza en sentido antihorario.
- Para que no haya dudas, `m.plano(…)` da τ con los dos signos. Con τ_xy = +30 MPa, `m.plano(0)` dice «τ_φ = −30 MPa (en el convenio de τ_xy, +30)». El segundo número es la τ_xy que tendría la pieza si se girase φ el eje x: positiva si sube en la cara del plano, mirándola como la cara derecha. Son la misma tensión. `m.plano(0).tau` guarda la primera.

**Las dos τ máximas.** La tercera tensión principal, perpendicular al plano, vale 0 y también cuenta. Si σ₁ y σ₂ tienen el mismo signo, la τ máxima está fuera del plano: con 100 y 60 MPa es 50 MPa, y no 20, y Tresca da 100 MPa. `m.tau_plano` es la del plano y `m.tau_max`, la absoluta.

**El dibujo.** `plot(m)` lo abre a pantalla completa y `plot(m, file='mohr.pdf')` lo exporta. En LaTeX (`Ctrl+L`) sale en TikZ, con los valores y los pasos.

<img src="capturas/mohr.svg" alt="Círculo de Mohr de tensiones.sx en el visor, con el cuadradito como está y girado" width="100%">

### En una viga

`v.mohr(3 [m], 5 [cm])` da el estado de un punto de una [viga](#vigas) con sección, con x desde la izquierda e y **desde arriba**. `v.mohr()` busca el punto con mayor Von Mises, que no siempre está en la fibra de arriba o en la de abajo: en una doble T corta suele estar donde el alma toca el ala.

```
q = v.mohr()                       en A, a 15 mm de arriba (justo debajo)
v.mohr(0 [m], 15 [mm]).debajo      en el alma, justo debajo del ala
```

- Donde el ancho cambia de golpe salen los dos estados, `.encima` y `.debajo`. Donde saltan V, M o N, `.izquierda` y `.derecha`.
- V positivo baja por la cara derecha del trozo, al revés que τ_xy. Por eso τ_xy = −V·Q/(I·b), y σ_x = N/A − M·y/I, con y hacia arriba desde el centroide.

**Lo que no calcula**: tensiones en tres dimensiones ni concentraciones de tensiones. En una viga, tampoco la σ_y que hay debajo de una carga ni las τ horizontales de las alas.

## Pandeo

`pandeo` da la carga con la que pandea una barra comprimida, en los dos planos. Sus datos son la sección, la longitud, E y el límite elástico.

```
t = seccion(tubo(88.9 [mm], 5 [mm]))
p = pandeo(t, 4 [m], 210 [GPa], 275 [MPa], apoyos='empotrada-libre', N=20 [kN])

plano    β  L_k [m]  i [mm]  λ       σ_E [MPa]  P_cr [kN]
los dos  2  8        29.716  269.22  28.596     37.687

λ         269.22      los dos planos, igual
λ_lím     86.815      donde σ_E = σ_e
P_c       37.687 kN   la carga con la que pandea
n         1.8844      P_c/N, con N = 20 kN
…
```

| `apoyos=` | β |
|---|---|
| `'empotrada-libre'` | 2 |
| `'biarticulada'` o `'articulada-articulada'` (si no se dice nada) | 1 |
| `'empotrada-articulada'` | 0.7 |
| `'biempotrada'` o `'empotrada-empotrada'` | 0.5 |

También vale el número: `beta=0.7`.

**Un dato distinto en cada plano** va por parejas: primero el del plano xy, en el que la barra se flexiona alrededor del eje z (I_z), y luego el del plano xz (I_y). Por ejemplo, `pandeo(s, (6 [m], 3 [m]), …)`, `beta=(1, 0.5)` o `curva=('b', 'c')`. Manda el plano con más esbeltez.

**Qué fórmula se usa**

- Si σ_E ≤ σ_e/2, vale **Euler**: σ_c = σ_E = π²E/λ².
- Si no, **Johnson-Ostenfeld**: σ_c = σ_e·(1 − σ_e/(4σ_E)). Nunca pasa de σ_e, por corta que sea la barra.
- λ_lím = π·√(E/σ_e) es la esbeltez con la que σ_E = σ_e. Hay problemas que dan Euler por bueno desde ahí. Entre λ_lím y √2·λ_lím los dos criterios no coinciden: se enseñan los dos resultados, y `p.Pc` es el de Johnson-Ostenfeld.

**Eurocódigo 3.** Con `curva='a'` calcula χ y N_b,Rd según EN 1993-1-1:2005, apartado 6.3.1. La curva (a0, a, b, c o d) la eliges tú, con la tabla 6.2 de la norma. γ_M1 vale 1.05 si no pones otro con `gamma_M1=`: mira el de tu anejo nacional.

**Secciones sin simetría.** Si los ejes z e y no son los principales, la barra pandea alrededor del de menor inercia: se usan I₁ e I₂. Si además los datos cambian de un plano a otro, se toma lo más desfavorable, y avisa.

**Qué da.** `p.Pcr`, `p.Pc`, `p.sigma_c`, `p.esbeltez`, `p.lambda_lim`, `p.n`, `p.chi` y `p.Nb`, y los de cada plano en `p.xy` y `p.xz`. `plot(p)` dibuja σ frente a λ, con la barra marcada.

**Lo que no calcula**: el pandeo por torsión, el pandeo lateral de vigas, la abolladura de chapas ni la flexión con compresión. Los perfiles abiertos de pared delgada pueden pandear antes por torsión.

La hoja [`tensiones.sx`](https://github.com/Dacongan/sextant/blob/main/examples/tensiones.sx) tiene un punto con su círculo, una viga corta y un puntal.

## Nombres en inglés

Cada función tiene también un nombre en inglés, y los dos valen siempre. Las que no están aquí se llaman igual en los dos idiomas.

| Español | Inglés | Español | Inglés |
|---|---|---|---|
| `agua` | `water` | `describir` | `describe` |
| `estado` | `state` | `ic_media` | `ci_mean` |
| `tabla` | `table` | `ic_proporcion` | `ci_proportion` |
| `diagrama` | `diagram` | `ic_varianza` | `ci_variance` |
| `aire` | `air` | `contraste_media` | `test_mean` |
| `mezcla` | `mix` | `contraste_proporcion` | `test_proportion` |
| `proceso` | `process` | `contraste_varianza` | `test_variance` |
| `bateria` | `coil` | `contraste_medias` | `test_two_means` |
| `humidificar` | `humidify` | `contraste_varianzas` | `test_two_variances` |
| `evaporativo` | `evaporative` | `ajuste_lineal` | `fit_linear` |
| `impulsion` | `supply` | `ajuste_pol` | `fit_poly` |
| `altitud` | `altitude` | `ajuste_exp` | `fit_exp` |
| `primitiva` | `antiderivative` | `ajuste_pot` | `fit_power` |
| `derivada` | `derivative` | `ajuste` | `fit` |
| `limite` | `limit_at` | `grafica_ajuste` | `fit_plot` |
| `trapecios` | `trapezoid` | `columnas` | `columns` |
| `tabla_datos` | `data_table` | `comun` | `common` |
| `edo` | `ode` | `flotacion` | `waterplane` |
| `punto_medio` | `midpoint` | `carena_cuadernas` | `sections_volume` |
| `euler_sis` | `euler_sys` | `carena_flotaciones` | `waterlines_volume` |
| `euler_imp_sis` | `euler_imp_sys` | `hidrostaticas` | `hydrostatics` |
| `rk4_sis` | `rk4_sys` | `estabilidad` | `stability` |
| `barrido` | `sweep` | `buscar_material` | `find_material` |
| `rango` | `rank` | `tension_deformacion` | `stress_strain` |
| `autovalores` | `eigen` | `referencia` | `reference` |
| `t_student` | `t_dist` | `elemento` | `element` |
| `f_snedecor` | `f_dist` | `gas_ideal` | `ideal_gas` |
| `curva_gz` | `gz_curve` | `diagrama_gz` | `gz_diagram` |
| `exponencial` | `exponential` | `trifasica` | `three_phase` |
| `laplace_inversa` | `inverse_laplace` | `compensar` | `compensate` |
| `seccion` | `section` | `rectangulo` | `rectangle` |
| `circulo` | `circle` | `tubo` | `tube` |
| `triangulo` | `triangle` | `poligono` | `polygon` |
| `perfil` | `profile` | `perfil_I` | `profile_I` |
| `perfil_U` | `profile_U` | `viga` | `beam` |
| `apoyo` | `support` | `empotrado` | `fixed` |
| `rotula` | `hinge` | `carga` | `load` |
| `repartida` | `distributed` | `momento` | `moment` |
| `pandeo` | `buckling` | | |

La humedad relativa es `HR` en español y `RH` en inglés, tanto en los datos (`aire(T=25, HR=50)`) como en el resultado (`a1.HR`).
