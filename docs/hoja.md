# Hoja: cálculo por líneas

Mientras escribes, las líneas se calculan de arriba abajo: una variable se usa en las líneas de debajo de donde se define. Para escribir las ecuaciones en cualquier orden, `Ctrl+R` resuelve la hoja como un sistema (ver [Sistemas de ecuaciones](#sistemas-de-ecuaciones-ctrlr)).

Para empezar con una hoja completa, abre una de las [hojas de ejemplo](index.md#hojas-de-ejemplo).

| Escribe | Qué hace |
|---|---|
| `P1 = 10 [bar]` | asigna; las unidades van **siempre entre corchetes** |
| `cp = 4.18 [kJ/kg·K]` | unidades compuestas, con `·`, `*` o `/` |
| `P1 [bar] = 10` | lo mismo que `P1 = 10 [bar]` |
| `P1 [kPa]` | muestra P1 en kPa |
| `P1*convert('bar', 'psi')` | multiplica por el factor de conversión, como en EES ([más](unidades.md#cambiar-de-unidad)) |
| `W = m*(h1 - h2) [kW]` | un corchete al final de la línea se aplica a todo el resultado |
| `"comentario"` o `// comentario` | comentarios, como en EES |
| `sat('R134a', T=-10 [C])` | el texto de los argumentos va entre comillas simples |
| `ans` | el resultado de la línea anterior |
| `P_1 * V_1 [m^3] = W_12` | despeja la única incógnita (ver abajo) |
| `Ctrl+R` | resuelve la hoja entera como sistema de ecuaciones, en cualquier orden (ver abajo) |
| `T2 ~ 300 [C]` | valor inicial de T2 para resolver el sistema |
| `0 <= x2 <= 1`, `x2 >= 0` | límites de x2 |
| `barrido(P1, 1 [bar], 9 [bar], eta)` | [tabla paramétrica](#tablas-paramétricas-barrido): resuelve la hoja para varios valores de P1 |
| `V = 230 ± 2 [V]` o `V = 230 +/- 2 [V]` | dato con [incertidumbre](#incertidumbres), que se propaga a los resultados |

- Como las unidades solo van entre corchetes, `m`, `s`, `h`, `g`, `V`, `A`, `t` o `K` se pueden usar como variables sin chocar con metro, segundo, hora, gramo, voltio, amperio, tonelada o kelvin.
- **Temperaturas:** `[C]`, `[ºC]` y `[°C]` son temperaturas absolutas en °C, así que `10 [C]` es 283,15 K. **Un salto de temperatura (ΔT) se escribe en `[K]`**: `dT = 10 [K]`. Dentro de una unidad compuesta, la C sí es un salto: `[kJ/kg·C]` es lo mismo que `[kJ/kg·K]`. En cambio, `[F]` es faradio; Fahrenheit se escribe `[ºF]` o `[°F]`.
- **Porcentajes:** un número escrito ya está en %: `50 [%]` es 50 %. Una cuenta se pasa a %: `W/Q [%]`, `sqrt(0.0625) [%]` (25 %) o `e4.x [%]`. Lo mismo con `[ppm]`. La humedad relativa de `aire(...)` ya va de 0 a 100, así que `a1.HR [%]` es 50 %; si la guardas antes en otra variable, no le pongas `[%]`.
- **Unidad detrás del nombre:** `phi [deg] = 30` es lo mismo que `phi = 30 [deg]`, y `V [L] = W/P` da V en litros. Si a la derecha hay una incógnita (`W [kJ] = P*V` sin saber P), la línea es una ecuación y se despeja.
- Las comillas dobles son comentarios, salvo dentro de los paréntesis de una llamada, donde son texto: `edo("y'' + 4*y = 0", "y(0)=1, y'(0)=0")  "oscilador"` tiene dos textos y un comentario. El texto también puede ir entre comillas simples (`estado('Water', P=P1, x=0)`). Como `//` empieza un comentario, no hay división entera.

Lo que se puede escribir en cada línea (también vale en `sextant calc "…"`):

| Escribe | Resultado |
|---|---|
| `2^3` o `2**3` | `8` (`^` es potencia) |
| `3+4j` o `3+4*j` | número complejo |
| `sqrt(-4)` | `2j  =  2.0000 ∠ 90.00°` |
| `a = 5` y en otra línea `a*2` | `10` |

- **Funciones:** `sqrt exp log ln log10 sin cos tan asin acos atan sinh cosh tanh abs degrees radians`.
- **Constantes:** `pi e j`.
- **Símbolos:** `x y z t s`.
- **Ángulos:** los de `pol` y `rect` van en **grados**. `sin`, `cos`, etc. trabajan en **radianes**, como siempre: `sin(radians(30))` o, en la Hoja, `sin(30 [deg])`.
- **Arcos en grados** (solo en la Hoja): `asin`, `acos`, `atan` y `atan2` con `[deg]` justo detrás se pasan a grados: `atan(1) [deg]` es 45° y `phi = acos(0.8) [deg]`, 36.87°. Con cualquier otra cuenta, `[deg]` solo pone la unidad. Si guardas antes el arco en una variable (`a = atan(1)`) o lo multiplicas (`2*atan(1)`), usa `degrees(a)` en lugar de `a [deg]`.

## Nombres de variables

En la columna de resultados, el panel de abajo y la tabla de la solución, los nombres se ven como se escriben a mano, al estilo EES. Solo cambia cómo se ven: en la Hoja y en los `.sx` se escriben igual.

| Escribe | Se ve |
|---|---|
| `Q_1`, `T_12`, `m_dot_1` | Q₁, T₁₂, ṁ₁ (los números, en subíndice) |
| `W_neto`, `T_sat`, `h_fg`, `P_baja` | W neto, T sat, h fg, P baja (las letras, a tamaño normal y en tenue) |
| `Q_dot`, `Q_dot_in`, `W_dot_net` | Q̇, Q̇ in, Ẇ net (punto de derivada) |
| `x_ddot`, `x_bar`, `v_hat` | ẍ, x̄, v̂ |
| `eta_th`, `rho`, `omega`, `OMEGA` | η th, ρ, ω, Ω (letras griegas: en minúscula, la minúscula) |
| `Delta_T`, `DELTA_h_1` | ΔT, Δh₁ (Δ va delante de lo que sigue) |

En la tabla, el espacio marca el texto que en la app sale en tenue: `W_neto` se ve como una W seguida de «neto» en un tono más apagado del mismo color, sin espacio ni guion bajo.

- Solo los números van en subíndice. Un subíndice con letras (`W_neto`, `h_2s`) se escribe a tamaño normal y en tenue, porque las letras en subíndice se leen mal y Unicode no las tiene todas.
- Varios subíndices se separan con comas: `T_in_1` se ve como T y «in,1» en tenue.
- En los errores, en las notas del resolvedor y en los límites no hay tenue: allí se ve el guion bajo (`η_th`, `Q̇_in`).
- Sin guion bajo no hay subíndice: `P1` se ve P1.
- El punto, la barra y el sombrero solo van sobre una letra: `Vol_dot` se ve como Vol y «dot» en tenue.

## Despejar una incógnita

Si una línea es una ecuación con **una sola variable sin valor**, Sextant la despeja y la guarda:

```
P_1 = 5 [bar]
W_12 = 30 [kJ]
P_1 * V_1 [m^3] = W_12      → V₁ = 0.06 m³   ⚠ despejada
Q = m*cp*(T_2 - T_1)        → T_2 en °C si T_1 está en °C
```

- La columna marca cada línea despejada con «V₁ = … ⚠ despejada», para que un nombre mal escrito no pase por una incógnita sin que te des cuenta.
- **Unidades**: antes de resolver, Pint comprueba que los dos lados sean compatibles; si no, el error dice qué da cada lado. La unidad de la incógnita sale del análisis dimensional. Para pedir otra, pega el corchete a la incógnita: `V_1 [L]`. Un corchete detrás de un número sigue siendo la unidad del número (`= 30 [kJ]`).
- **Cómo resuelve**: con las magnitudes en SI, primero de forma exacta con SymPy y, si no hay solución analítica, numérica con SciPy (lo avisa). Si hay varias soluciones (`x^2 = 4`), las muestra todas y asigna la positiva.
- `W = P*V` con `W` ya definida también es una ecuación (despeja `V`); con `W` sin definir es una asignación normal.
- Con dos incógnitas o más, la línea forma parte de un sistema: lo resuelve `Ctrl+R` (sección siguiente).

## Sistemas de ecuaciones (Ctrl+R)

Mientras escribes, las líneas que dependen de algo que aún no tiene valor (definido más abajo, o incógnita de varias ecuaciones) se marcan con `⧗ sistema · Ctrl+R`. Al pulsar `Ctrl+R` (o `F2`), toda la hoja se resuelve a la vez, como en EES:

```
"Turbina: ¿a qué presión sale para dar 3 MW?"
3 [MW] = m*(h1 - h2)                    → P2 = 0.14117 bar
h2 = estado('Water', P=P2, s=s1).h      → h2 = 2301.6 kJ/kg
h1 = estado('Water', P=P1, T=T1).h      → h1 = 3051.6 kJ/kg
s1 = estado('Water', P=P1, T=T1).s      → s1 = 7.1246 kJ/kg·K
m = 4 [kg/s]                            → m = 4 kg/s
P1 = 10 [bar]                           → P1 = 10 bar
T1 = 300 [C]                            → T1 = 300 °C
P2 ~ 1 [bar]                            → ~ 1 bar  valor inicial
0.01 [bar] <= P2 <= 10 [bar]            → límites  ✓ dentro
P2 [kPa]                                → 14.117 kPa
```

- **Cada línea con `=` es una ecuación**, también `P1 = 10 [bar]`. A su derecha sale la variable que resuelve (con su nombre si no es la de la izquierda: `P2 = 0.14117 bar`). Las líneas sin `=` (`P2 [kPa]`, `plot(...)`) se calculan después, con la solución.
- **Bloques**: Sextant mira qué variables salen en cada ecuación, separa el sistema en los bloques más pequeños que hay que resolver a la vez y los resuelve en orden. Un bloque de una ecuación se despeja (SymPy o SciPy); uno mayor se resuelve con `scipy.optimize` (`root` y, si no converge, `least_squares`). Si sobran o faltan ecuaciones, el error dice cuáles.
- **Valores iniciales y límites**: `T2 ~ 300 [C]` da el punto de partida; `0 <= x2 <= 1`, `x2 >= 0` o `x2 <= 1` dan los límites. Una incógnita que es un argumento de `estado`, `agua`, `sat`, `gas_ideal` o `aire` (`P=P2`) parte de 1 en la unidad de ese argumento (1 bar, 1 °C…) y sale en ella. Si desde ahí no llega, sobre todo con h y s, el error pide un **valor inicial** con su unidad: `h2 ~ 2900 [kJ/kg]`. También hace falta si va dentro de una cuenta (`P=2*P2`). La solución sale en la unidad del valor inicial.
- **Unidades**: antes de iterar, Pint comprueba cada ecuación y el error dice la línea que no cuadra. Una incógnita sale en la unidad pegada (`V_1 [L]`), en la de su valor inicial o en la que se deduce de la ecuación.
- **Complejos**: las incógnitas pueden ser complejas (corrientes de malla en alterna); por dentro se separan en parte real e imaginaria.
- **Termo en las ecuaciones**: `estado('Water', P=P2, s=s1).h`. Sirve cualquier función de Sextant.
- Debajo salen la tabla de la solución, los bloques en orden y el residuo máximo. Si algo falla, la línea se marca en rojo y el pie dice por qué. Al volver a escribir, la hoja vuelve al cálculo en vivo.
- En un sistema, `x`, `y`, `z`, `t` y `s` son incógnitas como cualquier otra variable, no símbolos de SymPy.
- **Desde la terminal**: `sextant solve ciclo.sx` (o `sextant resolver ciclo.sx`) muestra la solución sin abrir la interfaz.

## Incertidumbres

!!! formula "En fórmulas"

    Sextant recalcula la hoja con cada dato $x_i$ movido su incertidumbre $u_i$, y combina lo que cambia el resultado $y$:

    $$u_y = \sqrt{\sum_i \left(\frac{y(x_i + u_i) - y(x_i - u_i)}{2}\right)^2}$$

Un dato medido se escribe con su incertidumbre, y Sextant la propaga a todo lo que depende de él, mientras escribes y con `Ctrl+R`:

```
V = 230 ± 2 [V]             → V = 230 ± 2 V
R = 50 ± 1 [ohm]            → R = 50 ± 1 Ω
P = V^2/R [W]               → P = 1060 ± 30 W
```

Con el cursor en la línea de `P`, el panel de abajo dice cuánto aporta cada dato: R, ± 20 W (57 %); V, ± 20 W (43 %). Para mejorar el resultado, lo que más ayuda es medir mejor R.

| Escribe | Es |
|---|---|
| `V = 230 ± 2 [V]`, `V = (230 ± 2) [V]` o `V [V] = 230 ± 2` | 230 V, con ± 2 V |
| `V = 230 +/- 2 [V]` | lo mismo, sin buscar el signo ± en el teclado |
| `V = 230 [V] ± 1 [%]` | el 1 % del valor: ± 2.3 V |
| `L = 2 [m] ± 5 [mm]` | cada número con su unidad |
| `T1 = 25 ± 0.5 [C]` | 25 °C, con ± 0.5 °C |

- **`±` solo va en un dato**, en una línea `nombre = número ± número`. En las demás se usa la variable. Ojo con `+-`: `230 +- 2` es una resta y da 228.
- **Un solo corchete al final es de los dos números**: `230 ± 1 [%]` es 230 % con ± 1 %. Con dos, `230 ± 1 [%] [V]` son 230 V con ± 1 %, igual que `230 [V] ± 1 [%]`. Si el valor ya va en %, `50 [%] ± 2 [%]` va de 48 % a 52 %.
- **Cómo se calcula**: la hoja se repite con cada dato en su valor más u y menos u. La mitad de la diferencia es lo que aporta ese dato, y las aportaciones se suman en cuadratura: u² = u₁² + u₂² + … Es el método numérico de la guía [GUM](https://www.bipm.org/en/committees/jc/jcgm/publications) (JCGM 100:2008, apartado 5.1.3), y vale para cualquier función, también las de CoolProp y los sistemas de ecuaciones.
- **Los datos tienen que ser independientes.** Si dos medidas comparten error (el mismo termómetro mal calibrado), el resultado no vale. En cambio, una variable que sale varias veces se trata bien: `V - V` da 0 ± 0.
- **Todas las ± tienen que significar lo mismo**: todas incertidumbres típicas, o todas con el mismo nivel de confianza. El resultado sale en ese mismo sentido.
- **Redondeo**: la incertidumbre sale con 1 cifra significativa, y el valor, redondeado a la misma posición: `1060 ± 30 W`. Con `Ctrl+P` → *Incertidumbre con 2 cifras* sale `1058 ± 28 W`, y se guarda para la próxima vez. Con números muy grandes o muy pequeños, con exponente: `(1.23 ± 0.01)e6`. Es solo lo que se enseña: por dentro no se redondea nada.
- **Avisos (⚠)**: si el resultado es muy curvo en ese margen (`x^2` con `x = 0 ± 1`) o solo existe hacia un lado (un título que pasaría de 1), la incertidumbre es orientativa.
- Solo la llevan los **números reales**. Un estado, una matriz o un complejo salen sin ella; pide un número: `e1.h`, `abs(Z)`. `barrido(...)` y las gráficas de una función usan el valor central; las de datos, `plot(I, V)`, dibujan sus barras de error.
- Una hoja con `±` se guarda con la versión 2 del formato `.sx`: Sextant 1.0.1 y anteriores avisan al abrirla y no entienden esas líneas. Con `±` en una columna, la 3, que entiende la v1.3. Las demás hojas no cambian.

La hoja de ejemplo [`ensayo_bomba.sx`](https://github.com/Dacongan/sextant/blob/main/examples/ensayo_bomba.sx) calcula el rendimiento de una bomba a partir de cinco medidas.

## Columnas de datos

Una lista con comas es una columna, y las cuentas entre columnas van fila a fila, con sus unidades:

```
V = [1.02, 2.05, 2.98] ± 0.02 [V]
I = [0.101, 0.205, 0.301] ± [0.001, 0.002, 0.003] [A]
R = V/I                          → [10.1 ± 0.2, 10.0 ± 0.1, 9.9 ± 0.1] Ω
media(R)                         → 10.0 ± 0.1 Ω
tabla_datos(V, I, R)             la tabla, también en LaTeX
f = ajuste_lineal(I, V)          la recta, con sus unidades
plot(I, V, f)                    los puntos con sus barras de error y la recta
```

| Escribe | Es |
|---|---|
| `V = [1.02, 2.05] ± 0.02 [V]` | la misma incertidumbre en todas las filas |
| `V = [1.02, 2.05] ± [0.02, 0.03] [V]` | una por fila |
| `V = [1.02, 2.05] ± 1 [%] [V]` | el 1 % de cada valor |
| `V = [1.02, 2.05] ± comun(0.01) [V]` | la del aparato, igual en todas las filas; también `comun(1 [%])` |
| `V = [1.02, 2.05] ± 0.02 ± comun(0.01) [V]` | la de cada lectura y la del aparato |
| `d = columnas('ensayo.csv')` | un CSV con las cabeceras `V [V]`, `u(V) [V]` y `u_comun(V) [V]`: `d.V` ya lleva su unidad y su ± |

- **La incertidumbre de cada lectura es independiente** de las demás filas: al hacer la media de n datos, baja como 1/√n. **La del aparato, `comun(...)`, no**: mueve todas las filas a la vez, así que la media no la reduce y una resta como `V - V[0]` la cancela. Un `comun(1 [%])` es un error de escala: alarga o acorta todos los valores en la misma proporción, y se cancela en `V/V[0]`.
- **Dos columnas medidas con el mismo aparato no comparten su error.** Si `V1` y `V2` salen del mismo voltímetro y las dos llevan `comun(...)`, Sextant las trata como dos aparatos distintos, y en `V1 - V2` o `V1/V2` la incertidumbre sale mayor de lo que es. Para que se cancele, pon las dos medidas en la misma columna.
- **`tabla_datos`** redondea cada valor según su incertidumbre. `tabla_datos(V, I, cifras=2)` enseña 2 cifras solo en esa tabla, y `names=['U', 'I']` cambia las cabeceras.
- **Las gráficas, los ajustes ponderados y `tabla_datos` necesitan que la columna tenga nombre**: en `plot(t, V/I)` no se sabe el ± de `V/I`, y un aviso lo dice. Escribe antes `R = V/I`. Tampoco llevan barras las columnas que dependen de una incógnita de `Ctrl+R` o de un ajuste ponderado.
- **Un dato que falta** en un CSV sale como «—» y no se rellena. `media`, `sum`, `max` y `min` dan un error si falta alguno; `describir`, los ajustes y las gráficas dicen cuántas filas no cuentan.
- Las matrices con punto y coma siguen con su producto: `[1 2; 3 4]*[5; 6]`.
- **Hasta la v1.2.0, `[1, 2]*2` repetía la lista** y `[1, 2] + [3, 4]` las unía, como en Python. Ahora dan `[2, 4]` y `[4, 6]`.

Los pesos de un ajuste y el error típico están en [Estadística](estadistica.md), y las barras, en [Gráficas](graficas.md). La hoja de ejemplo [`ley_de_ohm.sx`](https://github.com/Dacongan/sextant/blob/main/examples/ley_de_ohm.sx) lo junta todo, con datos inventados.

## Tablas paramétricas (barrido)

`barrido(dato, desde, hasta, resultados…)` resuelve la hoja entera para varios valores de un dato y hace una tabla, como las tablas paramétricas de EES. Se calcula con `Ctrl+R` (o con `sextant solve hoja.sx`):

```
P_alta = 30 [bar]
…
barrido(P_alta, 10 [bar], 100 [bar], eta, x_4, n=10)      → ▸ tabla de 10 puntos
```

- Con el cursor en esa línea, la tabla sale en el panel de abajo y **`Ctrl+G` la dibuja** en el visor. La gráfica lleva el primer resultado y los que tengan su misma unidad.
- El dato tiene que estar escrito en la hoja con su valor (`P_alta = 30 [bar]`). El barrido no lo cambia: el resto de la hoja se queda con el valor escrito.
- Los resultados pueden ser variables o expresiones, con la unidad que quieras: `m [kg/h]`, `abs(I1) [A]`.
- `n=20` cambia el número de puntos (10 si no se dice nada).
- `file='tabla.csv'` guarda la tabla, y `file='grafica.pdf'` (o `.svg`, `.png`), la gráfica.
- Un punto sin solución queda vacío y debajo de la tabla sale el motivo.

La hoja de ejemplo [`rankine_presion.sx`](https://github.com/Dacongan/sextant/blob/main/examples/rankine_presion.sx) barre la presión de la caldera de un ciclo Rankine.

## Exportar a LaTeX

Esto exporta la hoja entera. Para citar valores sueltos en tu texto, con `\sx{P}`, mira [Informes en LaTeX](informe.md).

`Ctrl+L` en la Hoja, o `sextant latex ciclo.sx` en la terminal, escribe la hoja en un archivo `.tex`. También está en `Ctrl+P`. Hay dos formas:

- **Fragmento**: para incluirlo con `\input{ciclo}` en tu documento. Su primer comentario dice qué necesita tu preámbulo.
- **Documento completo** (`--document`): listo para compilar, con coma decimal si Sextant está en español y con punto si está en inglés.

| En la Hoja | En LaTeX |
|---|---|
| `P = V^2/R [kW]` | la fórmula tal como la escribiste, sin simplificar, y su resultado con la unidad |
| `V = 230 ± 2 [V]` | (230 ± 2) V; los resultados, redondeados según su incertidumbre |
| `tabla_datos(V, I, R)` | la tabla, con `booktabs` y `siunitx` |
| un ajuste | la ecuación con los nombres y las unidades de sus columnas, V = (10.0 ± 0.1) Ω · I + (0.01 ± 0.03) V, la tabla de los parámetros y cómo se ha hecho |
| `"comentario"` | texto |
| una hoja resuelta con `Ctrl+R` | las ecuaciones y, al final, una tabla con la solución |
| `barrido(...)` | la tabla y su gráfica |
| gráficas y diagramas | `ciclo-1.pdf`, `ciclo-2.pdf`…, al lado del `.tex` y ya incluidos |

- **Paquetes**: `amsmath`, `booktabs`, `graphicx` y `siunitx` (de 2021 o posterior). Con `pdflatex`, también `\usepackage[T1]{fontenc}`. Si hay una [sección](resistencia.md#secciones), una [viga](resistencia.md#vigas) o un [círculo de Mohr](resistencia.md#tensiones), también `tikz`.
- **Coma o punto**: en un fragmento, todos los números siguen a tu documento. Se fija con `\sisetup{output-decimal-marker={,}}`. Las gráficas llevan siempre punto.
- **En una subcarpeta**: si el fragmento y sus gráficas están en `hojas/`, pon `\graphicspath{{hojas/}}` en el preámbulo.
- **Si hace falta `Ctrl+R`**, la hoja se resuelve antes de exportarla.
- **No sobrescribe nada sin permiso**, ni el `.tex` ni las gráficas: la Hoja pregunta y la terminal pide `--force`. Si cambias algo a mano en el `.tex`, exporta después con otro nombre (`-o otro.tex`).
- **Si alguna línea tiene un error**, no se exporta, y el mensaje dice cuál.
- **Los resultados largos salen resumidos** en una línea: un estado, los pasos de `gauss`, la tabla de `rk4`… Un comentario en el `.tex` lo avisa. Para que salga un valor, pídelo en la hoja: `e1.h`.
- `P1` y `P_1` salen iguales, P₁. Si la hoja usa los dos, el segundo se deja como lo escribiste.

## Modo rápido y modo simbólico

Sextant elige el modo según lo que escribas:

```mermaid
flowchart LR
    A["Escribes una expresión"] --> B{"¿Usa x, y, z, t, s,<br/>solve, diff, integrate…<br/>o una variable simbólica?"}
    B -- no --> C["Modo rápido<br/>números con cmath<br/>sqrt(8) → 2.8284"]
    B -- sí --> D["Modo simbólico<br/>SymPy, resultado exacto<br/>sqrt(8)*x → 2⋅√2⋅x"]
```

- **Rápido** (por defecto): opera con números y da resultados decimales, también complejos. No carga SymPy, así que responde al instante.
- **Simbólico**: da el resultado exacto y su aproximación. Si ya tienes una variable que se llama como un símbolo (por ejemplo, `z = 3+4j`), `z` cuenta como esa variable, no como símbolo.
- **Para obtener un resultado exacto sin incógnitas**, usa `Rational`: `sqrt(Rational(8))` da `2⋅√2  ≈ 2.8284`.

> **Seguridad.** La Hoja (y `sextant calc`) rechaza `import`, `open`, `exec`, los nombres con `__` y cualquier cosa fuera de su lista de funciones. Aun así, no es un entorno aislado: está pensado para lo que escribes tú, no para evaluar texto que te pase otra persona.
