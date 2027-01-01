# Estadística

Distribuciones (normal, t, χ² y F y sus inversas; binomial, Poisson y exponencial), estadística descriptiva, intervalos de confianza, contrastes de hipótesis y ajustes por mínimos cuadrados. Los intervalos y contrastes aceptan los datos o solo su resumen (media, s, n).

!!! formula "En fórmulas"

    $$\bar x = \frac{1}{n}\sum x_i \qquad s = \sqrt{\frac{\sum (x_i - \bar x)^2}{n - 1}} \qquad \mu = \bar x \pm t_{\,1-\alpha/2,\;n-1}\,\frac{s}{\sqrt n}$$

    La recta $y = m\,x + b$ de mínimos cuadrados:

    $$m = \frac{\sum (x_i - \bar x)(y_i - \bar y)}{\sum (x_i - \bar x)^2} \qquad b = \bar y - m\,\bar x \qquad r^2 = 1 - \frac{\sum (y_i - m x_i - b)^2}{\sum (y_i - \bar y)^2}$$

    Las distribuciones discretas y la exponencial:

    $$\underbrace{\binom{n}{k}p^k(1-p)^{n-k}}_{\text{binomial}} \qquad \underbrace{\frac{\lambda^k e^{-\lambda}}{k!}}_{\text{Poisson}} \qquad \underbrace{P(X > x) = e^{-\lambda x}}_{\text{exponencial}}$$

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
