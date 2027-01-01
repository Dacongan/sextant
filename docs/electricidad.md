# Electricidad y fasores

## Complejos

!!! formula "En fórmulas"

    $$z = a + b\,\mathrm{j} = r\angle\varphi \qquad r = \sqrt{a^2 + b^2} \qquad \varphi = \operatorname{atan2}(b, a)$$

    $$\frac{1}{Z} = \frac{1}{Z_1} + \frac{1}{Z_2} + \dots \qquad S = U\,I^{*} = P + \mathrm{j}\,Q$$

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

!!! formula "Impedancias en alterna"

    $$\omega = 2\pi f \qquad Z_R = R \qquad Z_L = \mathrm{j}\,\omega L \qquad Z_C = \frac{1}{\mathrm{j}\,\omega C} \qquad \cos\varphi = \frac{P}{|S|}$$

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

!!! formula "En fórmulas"

    Con una estrella y la línea ideal, la tensión entre neutros sale de las admitancias $Y_k = 1/Z_k$ de las fases y la del neutro, $Y_N$, que vale 0 si no hay neutro:

    $$U_{N'N} = \frac{Y_R\,U_{RN} + Y_S\,U_{SN} + Y_T\,U_{TN}}{Y_R + Y_S + Y_T + Y_N} \qquad U_{NN'} = -\,U_{N'N}$$

    $$U_{R'N'} = U_{RN} + U_{NN'} \qquad I_R = Y_R\,U_{R'N'} \qquad S = \sum_k U_k\,I_k^{*}$$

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

!!! formula "En fórmulas"

    Con la línea ideal, para pasar de $\varphi_1$ a $\varphi_2$ con una tensión de línea $U$:

    $$Q_c = P\,(\tan\varphi_1 - \tan\varphi_2) \qquad C_\Delta = \frac{Q_c}{3\,\omega\,U^2} \qquad C_\lambda = 3\,C_\Delta$$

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
