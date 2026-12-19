<h1 align="center">Sextant</h1>

<p align="center">
  <b>Calculadora de ingeniería para la terminal.</b><br>
  Complejos y fasores, ecuaciones, termodinámica y psicrometría, con unidades,<br>
  en una app de pestañas o en una sola línea de comandos.
</p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-33ff66?style=flat-square&labelColor=000000">
  <img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-33ff66?style=flat-square&labelColor=000000">
  <img alt="Versión 0.8.0" src="https://img.shields.io/badge/versi%C3%B3n-0.8.0-ffb000?style=flat-square&labelColor=000000">
  <a href="https://github.com/Dacongan/sextant/actions/workflows/tests.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/Dacongan/sextant/tests.yml?branch=main&label=tests&style=flat-square&labelColor=000000"></a>
  <img alt="Solo terminal" src="https://img.shields.io/badge/solo-terminal-5f6f5f?style=flat-square&labelColor=000000">
</p>

<p align="center">
  <img src="docs/capturas/termo.svg" alt="Pestaña Termo de Sextant: campana del agua en el diagrama T-s, tres estados marcados y la tabla de propiedades" width="100%">
</p>

Sextant está pensado para clase: cálculos pesados y consultas rápidas sin salir de la terminal. Por ejemplo, operar con impedancias, resolver un sistema o sacar la entalpía del vapor a 10 bar y 300 °C, o el agua que condensa en una batería de frío. Las cuentas las hacen librerías probadas (SymPy, NumPy, CoolProp, Pint). Sextant pone la interfaz, los atajos y el formato de salida, que es como el de los libros.

---

## Contenido

- [En 30 segundos](#en-30-segundos)
- [Instalación](#instalación)
- [Dos formas de usarlo](#dos-formas-de-usarlo)
- [Recorrido por la interfaz](#recorrido-por-la-interfaz)
- [Hoja: cálculo por líneas](#hoja-cálculo-por-líneas)
- [Funciones de la Hoja](#funciones-de-la-hoja)
- [Gráficas 2D y 3D](#gráficas-2d-y-3d)
- [Termodinámica](#termodinámica)
- [Psicrometría](#psicrometría)
- [Unidades](#unidades)
- [Cómo funciona por dentro](#cómo-funciona-por-dentro)
- [Precisión: comprobado contra Çengel](#precisión-comprobado-contra-çengel)
- [Hoja de ruta](#hoja-de-ruta)
- [Desarrollo](#desarrollo)
- [Créditos y licencia](#créditos-y-licencia)

---

## En 30 segundos

```console
$ sextant calc "(3+4j)*(2-1j)"
10 + 5j  =  11.180 ∠ 26.57°

$ sextant calc "solve(x^2 - 2*x - 4, x)"
[1 - √5, 1 + √5]
≈ [-1.2361, 3.2361]

$ sextant table agua sobrecalentado 200 500 100 P=10
Water · Vapor sobrecalentado a 10 bar · referencia IAPWS
         T        v       u       h        s
        °C    m³/kg   kJ/kg   kJ/kg  kJ/kg·K
sat 179.88  0.19436  2582.7  2777.1    6.585
       200  0.20602  2622.2  2828.3   6.6955
       300  0.25799  2793.6  3051.6   7.1246
       400  0.30661  2957.9  3264.5   7.4669
       500  0.35411    3125  3479.1   7.7641

$ sextant psychro T=30 HR=50
Aire húmedo
T               30          °C
T húmeda        22.001      °C
T rocío         18.451      °C
HR              50          %
W               0.013373    kg/kg a.s.
...
```

Y `sextant`, sin nada más, abre la interfaz completa.

---

## Instalación

Necesitas **Python 3.11 o posterior** y [pipx](https://pipx.pypa.io), que instala programas de Python cada uno en su propio entorno:

```console
pipx install git+https://github.com/Dacongan/sextant
```

| Para… | Escribe |
|---|---|
| actualizar a la última versión | `pipx upgrade sextant` |
| desinstalar | `pipx uninstall sextant` |
| ver la versión | `sextant --version` |

No hace falta compilar nada: todas las dependencias, también CoolProp, se instalan ya compiladas. Los tests se ejecutan en cada cambio en Linux, macOS y Windows, con Python 3.11 y 3.14. En Windows, las rutas entre comillas se escriben tal cual: `file='C:\Users\yo\ts.pdf'`.

---

## Dos formas de usarlo

| | Interfaz (TUI) | Línea de comandos (CLI) |
|---|---|---|
| **Cómo** | `sextant` | `sextant calc "…"`, `solve`, `plot`, `thermo`, `table`, `psychro` |
| **Para qué** | sesiones de trabajo: historial, variables, diagramas | una respuesta al momento, o copiarla en un informe |
| **Arranque** | la interfaz sale al instante; SymPy y CoolProp se cargan detrás | `sextant calc "2+2"` responde en menos de 1 s |

`sx` es un alias corto de `sextant`, y los subcomandos tienen alias en español: `resolver`, `termo`, `tabla` y `psicro`.

```console
sextant                              # abre la interfaz en la pestaña Hoja
sextant ciclo.sx                     # abre esa hoja (o: sextant hoja ciclo.sx)
sextant solve ciclo.sx               # resuelve la hoja como sistema, sin abrir la interfaz
sextant thermo                       # abre la interfaz en la pestaña Termo
sextant psychro                      # abre la interfaz en la pestaña Psicro
sextant plot "x*y, (x,-1,1), (y,-1,1)" # abre una gráfica en el visor
sextant --help                       # ayuda; cada comando trae ejemplos (sextant thermo --help)
```

---

## Recorrido por la interfaz

La interfaz tiene un tema de terminal clásica: fondo negro, datos en verde fósforo, el punto activo en ámbar y ejes y líneas en gris tenue. Todo se maneja con el teclado (el ratón también funciona).

Se puede cambiar de tema con `Ctrl+P` → *Theme*: el texto y los diagramas toman los colores del tema elegido, también los ANSI como `ansi-dark`, que usan los colores de tu terminal. El tema elegido se guarda en `~/.config/sextant/config.json` y se aplica la próxima vez. Para probar uno sin guardarlo: `sextant --theme ansi-dark`. Las gráficas exportadas a PDF, SVG o PNG llevan siempre fondo blanco, sea cual sea el tema.

### Hoja

<img src="docs/capturas/hoja.svg" alt="Pestaña Hoja: a la izquierda las líneas de una turbina de vapor (con una ecuación despejada) y de un circuito de alterna, a la derecha el resultado de cada línea y abajo la tabla completa del estado de la línea del cursor" width="100%">

Es un editor de varias líneas, como en EES: cada línea se calcula sola y su resultado sale a la derecha, a su altura. Se recalcula cuando dejas de escribir, y si cambias una variable se actualizan las líneas que dependen de ella. Debajo aparece el resultado completo de la línea donde está el cursor (una tabla de vapor, los pasos de RK4…). Las hojas se guardan en archivos `.sx`. Son texto plano en UTF-8, y la primera línea (`// sx-format: 1 · Sextant 0.8.0`) indica la versión del formato; el editor no la muestra. Si abres una hoja guardada con un Sextant más nuevo, la app te avisa. Los `.sx` sin esa línea, de versiones anteriores, se abren igual.

<img src="docs/capturas/sistemas.svg" alt="Pestaña Hoja resuelta con Ctrl+R: una turbina escrita en desorden en la que la presión de salida se itera dentro de estado(), y dos corrientes de malla complejas; a la derecha el valor de cada línea y abajo la tabla de la solución, los bloques y los residuos" width="100%">

Con `Ctrl+R` (o `F2`), la Hoja se resuelve entera como un sistema de ecuaciones, en cualquier orden, como en EES. Debajo salen la tabla de la solución, los bloques en el orden en que se han resuelto y el residuo máximo. Ver [Sistemas de ecuaciones](#sistemas-de-ecuaciones-ctrlr).

<img src="docs/capturas/menu.svg" alt="Menú de funciones abierto con Ctrl+F sobre la Hoja: a la izquierda las categorías, en el centro las funciones de Termodinámica y a la derecha el formulario de estado, con la sustancia, la propiedad que se calcula, dos datos con su unidad y la vista previa de la entalpía" width="100%">

Con `Ctrl+F` se abre el **menú de funciones**, para no tener que recordar nombres ni argumentos. Las funciones van por categorías (Termodinámica, Psicrometría, Complejos, Sistemas, Cálculo, EDOs, Estadística, Naval y Gráficas), cada una con su descripción. Al elegir una sale su formulario, con una casilla por argumento, y debajo la **vista previa** del resultado, calculada como en la Hoja y con sus variables. `Enter` escribe en la Hoja, debajo del cursor, una línea normal que se puede editar y guardar, como `r1 = pol(Z)`. Termo y Psicro tienen un formulario propio: sustancia, propiedad que se calcula, dos datos con su unidad y referencia, que da por ejemplo `h1 = estado('Water', P=10 [bar], T=300 [C]).h`.

Si ya sabes cómo empieza el nombre, `Tab` lo completa en la Hoja y enseña abajo sus argumentos: `ajuste_l` + `Tab` → `ajuste_lineal(`.

### Termo

<img src="docs/capturas/termo-r134a.svg" alt="Pestaña Termo con R134a saturado a −10 °C en el diagrama p-h: campana, isoterma, líquido y vapor saturados en ámbar y la tabla con columnas f, g y fg" width="100%">

La pestaña tiene tres zonas:

- **Izquierda:** el fluido, con autocompletado, la referencia de entalpía y dos propiedades. Si das una sola, sale la saturación. Debajo está el historial numerado.
- **Centro:** el diagrama **T-s**, **p-h**, **P-v** o **h-s**. Dibuja la campana de saturación, la isobara o isoterma del estado, el estado activo en ámbar y los anteriores con su número.
- **Derecha:** todas las propiedades. En saturación, en columnas f, g y fg, como en las tablas de vapor.

Pulsando **Enter sobre la tabla**, el estado pasa a la Hoja como una línea que lo reproduce: `e1 = estado('Water', P=10 [bar], T=300 [C])  "Termo"`. Así queda escrito y se guarda con la hoja; luego usas `e1.h`, `e1.s`… Si `e1` ya existe, coge el siguiente nombre libre.

La tecla **`e`** abre el diagrama que se está viendo en el visor, con los estados del historial del mismo fluido, y propone guardarlo como `ts.pdf`, `ph.pdf`… (ver [Diagramas para LaTeX](#diagramas-para-latex)).

### Psicro

<img src="docs/capturas/psicro.svg" alt="Pestaña Psicro: diagrama psicrométrico con curvas de humedad relativa y entalpía, cuatro estados unidos por procesos y el balance del último proceso" width="100%">

Es el diagrama psicrométrico (T frente a W), con las curvas de humedad relativa y, si las activas, las líneas de h, T húmeda y v constantes. Cada estado nuevo se une al anterior, de modo que se ve el proceso, por ejemplo enfriar, condensar, mezclar o recalentar. A la derecha aparece el balance de ese proceso por kg de aire seco: q sensible, latente y total, ΔW y SHF. **Enter sobre la tabla** manda el estado a la Hoja: `a1 = aire(T=25, HR=50)  "Psicro"`. La tecla **`e`** abre la carta en el visor, con los estados a la misma presión unidos en orden, y propone guardarla como `carta.pdf`.

### Teclado

| Tecla | Acción |
|---|---|
| `Enter` | calcula (en la Hoja, nueva línea: se calcula sola) |
| `Tab` / `Shift+Tab` | pasa a la casilla siguiente o anterior |
| `Ctrl+S` (en la Hoja) | guarda la hoja en un `.sx` |
| `Ctrl+R` o `F2` (en la Hoja) | ▶ Resolver: resuelve la hoja entera como sistema de ecuaciones |
| `Ctrl+O` (en la Hoja) | abre un `.sx` |
| `Ctrl+G` (en la Hoja) | abre en el visor la gráfica de la línea del cursor |
| `Ctrl+F` (en la Hoja) | menú de funciones: elige una, rellena su formulario y `Enter` la escribe en la Hoja |
| `Tab` (en la Hoja, tras el principio de un nombre) | completa el nombre de la función y enseña sus argumentos |
| `Esc` | va a la barra de pestañas |
| `←` / `→` o `1`–`3` (en la barra) | cambia de pestaña |
| `Enter` o `↓` (en la barra) | entra en la pestaña |
| `Enter` sobre la tabla (Termo, Psicro) | envía el estado a la Hoja |
| `e` (Termo, Psicro) | abre el diagrama en el visor para exportarlo a PDF, SVG o PNG |
| `Ctrl+P` | paleta de comandos; escribe el nombre de una pestaña para saltar a ella, o *Theme* para cambiar de tema |
| `Ctrl+Q` | sale de la app |

---

## Hoja: cálculo por líneas

Mientras escribes, las líneas se calculan de arriba abajo: una variable se usa en las líneas de debajo de donde se define. Para escribir las ecuaciones en cualquier orden, `Ctrl+R` resuelve la hoja como un sistema (ver [Sistemas de ecuaciones](#sistemas-de-ecuaciones-ctrlr)).

| Escribe | Qué hace |
|---|---|
| `P1 = 10 [bar]` | asigna; las unidades van **siempre entre corchetes** |
| `cp = 4.18 [kJ/kg·K]` | unidades compuestas, con `·`, `*` o `/` |
| `P1 [kPa]` | muestra P1 en kPa |
| `W = m*(h1 - h2) [kW]` | un corchete al final de la línea se aplica a todo el resultado |
| `"comentario"` o `// comentario` | comentarios, como en EES |
| `sat('R134a', T=-10 [C])` | el texto de los argumentos va entre comillas simples |
| `ans` | el resultado de la línea anterior |
| `P_1 * V_1 [m^3] = W_12` | despeja la única incógnita (ver abajo) |
| `Ctrl+R` o `F2` | resuelve la hoja entera como sistema de ecuaciones, en cualquier orden (ver abajo) |
| `T2 ~ 300 [C]` | valor inicial de T2 para resolver el sistema |
| `0 <= x2 <= 1`, `x2 >= 0` | límites de x2 |

- Como las unidades solo van entre corchetes, `m`, `s`, `h`, `g`, `V`, `A`, `t` o `K` se pueden usar como variables sin chocar con metro, segundo, hora, gramo, voltio, amperio, tonelada o kelvin.
- **Temperaturas:** `[C]`, `[ºC]` y `[°C]` son temperaturas absolutas en °C, así que `10 [C]` es 283,15 K. **Un salto de temperatura (ΔT) se escribe en `[K]`**: `dT = 10 [K]`. Dentro de una unidad compuesta, la C sí es un salto: `[kJ/kg·C]` es lo mismo que `[kJ/kg·K]`. En cambio, `[F]` es faradio; Fahrenheit se escribe `[ºF]` o `[°F]`.
- Las comillas dobles son comentarios, así que el texto va entre comillas simples. Por eso tampoco hay división entera (`//`).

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
- **Ángulos:** los de `pol` y `rect` van en **grados**. `sin`, `cos`, etc. trabajan en **radianes**, como siempre: `sin(radians(30))`.

### Despejar una incógnita

Si una línea es una ecuación con **una sola variable sin valor**, Sextant la despeja y la guarda:

```
P_1 = 5 [bar]
W_12 = 30 [kJ]
P_1 * V_1 [m^3] = W_12      → 0.06 m³   ⚠ despejada V_1
Q = m*cp*(T_2 - T_1)        → T_2 en °C si T_1 está en °C
```

- La columna marca cada línea despejada con «⚠ despejada V_1», para que un nombre mal escrito no pase por una incógnita sin que te des cuenta.
- **Unidades**: antes de resolver, Pint comprueba que los dos lados sean compatibles; si no, el error dice qué da cada lado. La unidad de la incógnita sale del análisis dimensional. Para pedir otra, pega el corchete a la incógnita: `V_1 [L]`. Un corchete detrás de un número sigue siendo la unidad del número (`= 30 [kJ]`).
- **Cómo resuelve**: con las magnitudes en SI, primero de forma exacta con SymPy y, si no hay solución analítica, numérica con SciPy (lo avisa). Si hay varias soluciones (`x^2 = 4`), las muestra todas y asigna la positiva.
- `W = P*V` con `W` ya definida también es una ecuación (despeja `V`); con `W` sin definir es una asignación normal.
- Con dos incógnitas o más, la línea forma parte de un sistema: lo resuelve `Ctrl+R` (sección siguiente).

### Sistemas de ecuaciones (Ctrl+R)

Mientras escribes, las líneas que dependen de algo que aún no tiene valor (definido más abajo, o incógnita de varias ecuaciones) se marcan con `⧗ sistema · Ctrl+R`. Al pulsar `Ctrl+R` (o `F2`), toda la hoja se resuelve a la vez, como en EES:

```
"Turbina: ¿a qué presión sale para dar 3 MW?"
3 [MW] = m*(h1 - h2)                    → P2 = 0.14117 bar
h2 = estado('Water', P=P2, s=s1).h      → 2301.6 kJ/kg
h1 = estado('Water', P=P1, T=T1).h      → 3051.6 kJ/kg
s1 = estado('Water', P=P1, T=T1).s      → 7.1246 kJ/kg·K
m = 4 [kg/s]                            → 4 kg/s
P1 = 10 [bar]                           → 10 bar
T1 = 300 [C]                            → 300 °C
P2 ~ 1 [bar]                            → ~ 1 bar  valor inicial
0.01 [bar] <= P2 <= 10 [bar]            → límites  ✓ dentro
P2 [kPa]                                → 14.117 kPa
```

- **Cada línea con `=` es una ecuación**, también `P1 = 10 [bar]`. A su derecha sale la variable que resuelve (con su nombre si no es la de la izquierda: `P2 = 0.14117 bar`). Las líneas sin `=` (`P2 [kPa]`, `plot(...)`) se calculan después, con la solución.
- **Bloques**: Sextant mira qué variables salen en cada ecuación, separa el sistema en los bloques más pequeños que hay que resolver a la vez y los resuelve en orden. Un bloque de una ecuación se despeja (SymPy o SciPy); uno mayor se resuelve con `scipy.optimize` (`root` y, si no converge, `least_squares`). Si sobran o faltan ecuaciones, el error dice cuáles.
- **Valores iniciales y límites**: `T2 ~ 300 [C]` da el punto de partida; `0 <= x2 <= 1`, `x2 >= 0` o `x2 <= 1` dan los límites. Una incógnita que va dentro de `estado(...)` **necesita valor inicial**: CoolProp no puede empezar desde 1 en SI, y el error lo pide. La solución sale en la unidad del valor inicial (P2 en bar).
- **Unidades**: antes de iterar, Pint comprueba cada ecuación y el error dice la línea que no cuadra. Una incógnita sale en la unidad pegada (`V_1 [L]`), en la de su valor inicial o en la que se deduce de la ecuación.
- **Complejos**: las incógnitas pueden ser complejas (corrientes de malla en alterna); por dentro se separan en parte real e imaginaria.
- **Termo en las ecuaciones**: `estado('Water', P=P2, s=s1).h`. Sirve cualquier función de Sextant.
- Debajo salen la tabla de la solución, los bloques en orden y el residuo máximo. Si algo falla, la línea se marca en rojo y el pie dice por qué. Al volver a escribir, la hoja vuelve al cálculo en vivo.
- En un sistema, `x`, `y`, `z`, `t` y `s` son incógnitas como cualquier otra variable, no símbolos de SymPy.
- **Desde la terminal**: `sextant solve ciclo.sx` (o `sextant resolver ciclo.sx`) muestra la solución sin abrir la interfaz.

### Modo rápido y modo simbólico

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

---

## Funciones de la Hoja

Todas las funciones de Sextant se usan escribiéndolas en una línea de la Hoja (o en `sextant calc "…"`). Aquí van por categorías, las mismas del menú `Ctrl+F`, que las escribe por ti.

### Termodinámica

`estado`, `agua`, `sat`, `tabla` y `diagrama`: estados y saturación de cualquier fluido de CoolProp, tablas tipo Çengel y diagramas. Ejemplos en [Termodinámica en la Hoja](#termodinámica-en-la-hoja). Para verlos sobre la campana, la pestaña Termo.

### Psicrometría

`aire`, `proceso`, `mezcla`, `impulsion`…: estados del aire húmedo y balances de sus procesos. Ejemplos en [Procesos](#procesos). Para verlos en la carta, la pestaña Psicro.

### Complejos

| Escribe | Resultado |
|---|---|
| `pol(3+4j)` | `(5, 53.13)`: módulo y ángulo en grados |
| `rect(10, -30)` | `8.6603 - 5j  =  10.000 ∠ -30.00°` |
| `par(10, 5j, -8j)` | `6.4 + 4.8j  =  8.0000 ∠ 36.87°` (impedancias en paralelo) |
| `power(230, 5-2j)` | `1150 + 460j  =  1238.6 ∠ 21.80°` (S = V·I*, fasores eficaces) |
| `roots(-8, 3)` | las 3 raíces cúbicas de −8 |

- `conj` (conjugado), `re` e `im` (parte real e imaginaria).
- Los ángulos de `pol` y `rect` van en **grados**.

#### Electricidad

Las unidades eléctricas van entre corchetes como las demás, y los complejos pueden llevar unidad:

```
U = rect(230, 30) [V]          → (199.19 + 115j  =  230.00 ∠ 30.00°) V
Z = (3 + 4j) [ohm]             → (3 + 4j  =  5.0000 ∠ 53.13°) Ω
I = U/Z                        → (42.302 - 18.07j  =  46.000 ∠ -23.13°) A
S = U*conj(I)                  → (6.348 + 8.464j  =  10.580 ∠ 53.13°) kVA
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

### Sistemas

| Escribe | Resultado |
|---|---|
| `linear([[2,1],[1,-1]], [3,0])` | `[1, 1]` (sistema A·x = b; admite complejos) |
| `solve([x+y-3, x-y-1], [x, y])` | `{x: 2, y: 1}` |
| `nsolve(cos(x)-x, x, 1)` | solución numérica desde x = 1 |

#### Matrices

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
- Las matrices no admiten unidades.
- Si el sistema es indeterminado, `gauss` da la solución general con parámetros t₁, t₂…; si es incompatible, lo dice.

### Cálculo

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

### EDOs

| Escribe | Resultado |
|---|---|
| `edo("y'' + 4*y = 0", "y(0)=1, y'(0)=0")` | `y(x) = cos(2⋅x)` |
| `rk4(x + y, 0, 1, 0.1, 0.5)` | y' = x + y con y(0) = 1, paso 0.1 hasta x = 0.5: tabla con k₁…k₄ y error |
| `rk4_sis("y' = z, z' = -4*y", 0, [1, 0], 0.1, 1)` | sistema de EDOs: tabla con los k de cada incógnita en cada paso |
| `rk4_sis("y'' + 4*y = 0", 0, [1, 0], 0.1, 1)` | la pasa a sistema (y1 = y, y2 = y') y la resuelve igual |

Los métodos de EDOs tienen todos la misma forma, `método(f, x0, y0, h, xf)`: `euler` (o `euler_exp`), `euler_imp`, `heun`, `rk2` (o `punto_medio`) y `rk4`. Para sistemas, `método("ecuaciones", x0, [y0, …], h, xf)`: `euler_sis`, `euler_imp_sis` y `rk4_sis`. Las ecuaciones van entre comillas, separadas por comas; la solución exacta solo se busca si el sistema es lineal de coeficientes constantes.

### Estadística

Distribuciones (normal, t, χ² y F y sus inversas), estadística descriptiva, intervalos de confianza, contrastes de hipótesis y ajustes por mínimos cuadrados. Los intervalos y contrastes aceptan los datos o solo su resumen (media, s, n).

| Escribe | Resultado |
|---|---|
| `normal(1.96)` | `P(Z ≤ 1.96) = 0.975`, la cola derecha, dos colas y la densidad (`mu=`, `sigma=` para otra normal) |
| `zq(0.975)`, `tq(0.975, 10)` | `1.96`, `2.2281`: el valor con P(X ≤ q) = p (también `chi2q` y `fq`) |
| `t_student(2, 5)`, `chi2(3, 4)`, `f_snedecor(2, 3, 4)` | probabilidades de la t, la χ² y la F |
| `describir([4.1, 3.9, 4.3, 4.0])` | n, media, s, s², error típico, cuartiles, mínimo y máximo |
| `ic_media(datos)` o `ic_media(mean=4.1, s=0.2, n=10)` | intervalo de confianza de la media (z si das `sigma=`, si no t); también `ic_proporcion` e `ic_varianza` |
| `contraste_media(datos, mu0=4, alt='>')` | estadístico, p-valor, región crítica y si se rechaza H₀ (`alpha=0.05`) |
| `contraste_proporcion`, `contraste_varianza`, `contraste_medias`, `contraste_varianzas` | los demás contrastes (`equal_var=False` para Welch) |
| `ajuste_lineal([1 2.1; 2 3.9; 3 6.2; 4 7.8])` | `y = 1.94*x + 0.15`, m y b ± error típico, intervalos, r y r² |
| `ajuste_pol(x, y, degree=2)` | polinomio de mínimos cuadrados |
| `ajuste_exp(x, y)`, `ajuste_pot(x, y)` | y = a·e^(b·x) e y = a·x^b, linealizando ln y |
| `ajuste('a*exp(-b*x) + c', x, y, p0=[4, 1, 1])` | cualquier modelo, con `curve_fit` |
| `grafica_ajuste(f, file='ajuste.pdf')` | puntos y curva del ajuste; `Ctrl+G` la abre en el visor |
| `d = columnas('datos.csv')` | lee las columnas de un CSV: `d.t`, `d.T`… según la cabecera, o `d.c0`, `d.c1`… |

- Los datos van como lista (`[1, 2, 3]`), fila (`[1 2 3]`) o columna (`[1; 2; 3]`). En los ajustes se puede pegar una matriz de dos columnas, x e y.
- `alt` es `'two-sided'` (o `'≠'`), `'<'` o `'>'`; `conf=0.99` cambia el nivel de confianza.
- `columnas` acepta `,`, `;` o tabulador como separador; con `;` o tabulador, la coma decimal.

### Naval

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

- `rule='simpson'` (Simpson 1/3, por defecto), `rule='3/8'` o `rule='trapecios'`. Si el número de intervalos no vale para la regla, el error dice en qué cuaderna o flotación falla.
- x se mide desde la perpendicular de popa (la primera cuaderna está en `x0`, por defecto 0) y z desde la quilla (`z0`). La maestra es el centro de las cuadernas y las distancias a ella son positivas hacia proa.
- Semimangas y áreas van en m y m²; los pasos aceptan unidades (`10 [m]`, `200 [cm]`) o un número en metros.

---

## Gráficas 2D y 3D

`plot` dibuja en la terminal y, con `file=`, guarda la gráfica en PDF, SVG o PNG (fondo blanco, listo para LaTeX). Con una variable la gráfica es 2D y con dos es una superficie 3D `z = f(x, y)`. Si no das el rango, va de -10 a 10.

| Escribe | Resultado |
|---|---|
| `plot(sin(x), cos(x), (x, 0, 2*pi))` | dos curvas en la misma gráfica |
| `plot(sin(x)*cos(y), (x, -3, 3), (y, -3, 3))` | superficie 3D, en la vista clásica (elevación 30°, azimut -60°) |
| `plot(rk4(y, 0, 1, 0.2, 1), euler(y, 0, 1, 0.2, 1))` | los puntos de cada método y la solución exacta |
| `plot(rk4_sis("y'' + 4*y = 0", 0, [1, 0], 0.2, 5))` | cada incógnita del sistema (y1 e y2) con su solución exacta |
| `plot(edo("y'' + 4*y = 0", "y(0)=1, y'(0)=0"), (x, 0, 5))` | la solución de `dsolve` |
| `plot(x^2 - y^2, (x, -1, 1), (y, -1, 1), view=(20, 45), file="silla.pdf")` | exporta en 3D con la vista que elijas |

En la Hoja, una gráfica sale como «▸ gráfica 2D» y `Ctrl+G` la abre en un **visor**; en la CLI, `sextant plot "…"` abre el mismo visor (`sextant calc "plot(…)"` la saca en texto).

| Tecla (en el visor) | Acción |
|---|---|
| `←` / `→` | gira el azimut 10° (con `Shift`, 1°) |
| `↑` / `↓` | cambia la elevación 10° (con `Shift`, 1°) |
| `r` | vuelve a la vista clásica |
| `e` | exporta a PDF, SVG o PNG con la vista que se ve en pantalla |
| `Esc` | cierra el visor (escribe `ans` para volver a abrirlo) |

Abajo se ve la vista actual como `view=(elev, azim)`, para repetirla después en `plot(..., view=(...))`. En la terminal, la superficie es una malla transparente; en el PDF, una superficie con sombreado.

### Diagramas para LaTeX

Los diagramas de Termo y Psicro se exportan con el mismo exportador, en blanco y negro sobre fondo blanco:

- **Termo** (T-s, p-h con P logarítmica, P-v log-log y h-s): la campana en gris, la isobara o isoterma de cada estado con su etiqueta y los estados numerados.
- **Psicro**: humedad relativa del 10 al 100 %, líneas de h, T húmeda y v constantes en gris claro, el eje W a la derecha como en las cartas de ASHRAE y los estados numerados y unidos por los procesos.

| Desde | Cómo |
|---|---|
| la Hoja | `diagrama(e1, e2, 'p-h')`, `diagrama(a1, a2, a3)`; con `file='ts.pdf'` lo guarda y con `Ctrl+G` lo abre en el visor |
| las pestañas | tecla `e` en Termo o Psicro |
| la CLI | `sextant thermo agua P=10bar T=300C --diagram p-h --file ph.pdf`, `sextant psychro T=30 HR=50 --file carta.pdf` (sin `--file`, `--diagram` lo abre en el visor) |

En Termo, un `sat(...)` cuenta como dos estados (líquido y vapor saturados). Mezclar fluidos, referencias o presiones distintas en un mismo diagrama da error. En Psicro, `join=False` deja los puntos sin unir.

---

## Termodinámica

Las propiedades se calculan con [CoolProp](http://www.coolprop.org), con ecuaciones de estado de referencia: **240 fluidos**.

| Grupo | Ejemplos |
|---|---|
| Agua | IAPWS-95, la formulación de referencia |
| Refrigerantes naturales (6) | amoniaco (R717), CO₂ (R744), propano (R290), isobutano (R600a), butano, propileno |
| Refrigerantes sintéticos (44) | R134a, R32, R1234yf, R1234ze(E), R1233zd(E), R22, R123, R245fa… |
| Mezclas con modelo propio (4) | R404A, R407C, R410A, R507A |
| Mezclas aproximadas (103) | R448A, R449A, R452A, R454B, R454C, R455A, R513A… |
| Otros fluidos (82) | aire, nitrógeno, oxígeno, hidrógeno, helio, metano… |

Los nombres se aceptan en mayúsculas o minúsculas, con o sin guion (`r134a`, `R-134a`), en español (`agua`, `amoniaco`, `propano`) o por su número R (`R717`). `sextant thermo --lista` los muestra todos.

### Un estado: dos propiedades cualesquiera

```console
$ sextant thermo agua P=10bar T=300C
Water · vapor sobrecalentado · referencia IAPWS
         valor  unidad
T          300  °C
P           10  bar
h       3051.6  kJ/kg
s       7.1246  kJ/kg·K
v      0.25799  m³/kg
u       2793.6  kJ/kg
x            —
cp      2.1425  kJ/kg·K
cv      1.6096  kJ/kg·K
γ        1.331
ρ       3.8762  kg/m³
c       578.49  m/s
μ   2.0205e-05  Pa·s
k     0.045122  W/m·K
Pr     0.95939
```

- **Propiedades que se pueden dar:** `T P h s u v rho x`. CoolProp no admite los pares T-u, h-u ni s-u.
- **Fase:** sale en español: líquido comprimido, líquido saturado, mezcla saturada, vapor saturado, vapor sobrecalentado o fluido supercrítico.
- **Dentro de la campana:** cp, cv, la velocidad del sonido y las propiedades de transporte (μ, k, Pr) no están definidas, y salen como `—`.

### Saturación: una sola propiedad

<details>
<summary><b>Ver la salida de <code>sextant thermo agua P=10</code></b></summary>

```console
$ sextant thermo agua P=10
Water · saturación · referencia IAPWS
    líquido (f)   vapor (g)       fg  unidad
T        179.88      179.88           °C
P            10          10           bar
h        762.52      2777.1   2014.6  kJ/kg
s        2.1381       6.585    4.447  kJ/kg·K
v     0.0011272     0.19436  0.19323  m³/kg
u        761.39      2582.7   1821.4  kJ/kg
ρ        887.13       5.145           kg/m³
cp       4.4045      2.7114           kJ/kg·K
μ    0.00015049  1.4981e-05           Pa·s
k       0.67133    0.034812           W/m·K
Pr      0.98733      1.1668
σ = 0.042065 N/m
```
</details>

Las mezclas zeotrópicas tienen **deslizamiento** (*glide*): a una misma presión, el líquido empieza a hervir (punto de burbuja) a menos temperatura de la que necesita el vapor para empezar a condensar (punto de rocío). Sextant lo muestra:

```console
$ sextant thermo R454B P=5
R454B · saturación · referencia CoolProp por defecto · aproximado (reglas de mezcla)
    líquido (f)   vapor (g)        fg  unidad
T       -12.798     -11.391            °C
...
deslizamiento = 1.4069 K
```

### Tablas tipo Çengel

Tablas con el rango y el paso que quieras (hasta 200 filas). La fila «sat» es la de saturación a esa presión; las filas por encima del punto crítico se saltan y se indican al pie.

```console
sextant table agua satT 0 100 10                    # saturación por temperatura (como la A-4)
sextant table agua satP 1 10 1                      # saturación por presión (A-5)
sextant table agua sobrecalentado 200 600 50 P=10   # vapor sobrecalentado (A-6)
sextant table agua liquido 20 260 20 P=5MPa         # líquido comprimido (A-7)
sextant tabla R134a satT -40 40 5                   # cualquier fluido (alias: tabla)
```

<details>
<summary><b>Ver la salida de <code>sextant table R134a satT -20 10 10</code></b></summary>

```console
$ sextant table R134a satT -20 10 10
R134a · Saturación por temperatura · referencia ASHRAE
  T       P          vf        vg      uf     ufg      ug      hf     hfg      hg       sf      sfg       sg
 °C     bar       m³/kg     m³/kg   kJ/kg   kJ/kg   kJ/kg   kJ/kg   kJ/kg   kJ/kg  kJ/kg·K  kJ/kg·K  kJ/kg·K
-20  1.3273  0.00073623   0.14739  25.394  193.45  218.85  25.492  212.92  238.41  0.10464  0.84108  0.94571
-10   2.006  0.00075351   0.09959  38.401  186.14  224.54  38.553  205.97  244.52  0.15504   0.7827  0.93774
  0   2.928  0.00077233  0.069309   51.63  178.54  230.17  51.856   198.6  250.46  0.20439  0.72709  0.93148
 10  4.1461  0.00079305  0.049442  65.104  170.57  235.68  65.433  190.74  256.17  0.25286  0.67364   0.9265
```
</details>

En las mezclas con deslizamiento, la T o la P salen en dos columnas: burbuja (f) y rocío (g).

### Referencia de entalpía y entropía

h y s no tienen un cero absoluto: cada tabla los mide desde un estado de referencia, y cada salida de Sextant dice cuál usa.

| Referencia | Definición | Se usa en |
|---|---|---|
| **ASHRAE** (por defecto) | h = 0 y s = 0 en el líquido saturado a −40 °C | Çengel y tablas americanas |
| **IIR** | h = 200 kJ/kg y s = 1 kJ/kg·K en el líquido saturado a 0 °C | apuntes europeos y diagramas de fabricantes |
| **NBP** | h = 0 y s = 0 en el líquido saturado a 1 atm | |
| **IAPWS** | la del agua (líquido en el punto triple) | siempre en el agua |

Se cambia con `--ref IIR` en la CLI, con el selector de la pestaña Termo o con `estado('R134a', 'IIR', …)` en la Hoja. Cuando una referencia no se puede aplicar a un fluido (por ejemplo, ASHRAE en R14, cuyo punto crítico está por debajo de −40 °C), se usa la de CoolProp y se indica. Las mezclas sin modelo propio salen marcadas como «aproximado (reglas de mezcla)».

### Termodinámica en la Hoja

| Escribe | Resultado |
|---|---|
| `agua(P=10, T=300)` | la tabla del estado |
| `h1 = agua(P=10, T=300).h` | `3051.6 kJ/kg` |
| `h1 - sat(P=10).liquid.h` | `2289.1 kJ/kg` (las unidades se mantienen al operar) |
| `sat('R134a', T=-10).vapor.h` | `244.52 kJ/kg` |
| `estado('R410A', P=10 [bar], T=40 [C])` | cualquier fluido |
| `estado('R134a', 'IIR', T=0, x=0).h` | `200 kJ/kg` (otra referencia) |
| `tabla('agua', 'satT', 0, 100, 10)` | una tabla tipo Çengel |
| `ans.hg[3]` | un valor de esa tabla (columna `hg`, cuarta fila) |
| `diagrama(e1, e2, 'T-s')` | el diagrama con los estados numerados (`file='ts.pdf'` lo exporta) |

---

## Psicrometría

Aire húmedo con CoolProp: modelo de gas real, válido también bajo cero (con escarcha) y a cualquier altitud.

```console
sextant psychro T=25 HR=50               # a 1 atm
sextant psychro T=30 Twb=22              # con la temperatura húmeda
sextant psychro T=25 HR=50 altitud=1500  # a 1500 m (atmósfera estándar ASHRAE)
sextant psicro T=20 W=8g/kg P=95kPa      # alias en español
```

<details>
<summary><b>Ver la salida completa de <code>sextant psychro T=30 HR=50</code></b></summary>

```console
$ sextant psychro T=30 HR=50
Aire húmedo
T               30          °C
T húmeda        22.001      °C
T rocío         18.451      °C
HR              50          %
W               0.013373    kg/kg a.s.
Ws              0.027333    kg/kg a.s.
μ (grado sat.)  0.48925
pv              2.1328      kPa
h               64.356      kJ/kg a.s.
v               0.87696     m³/kg a.s.
ρ               1.1556      kg/m³
cp              1.0317      kJ/kg a.s.·K
viscosidad      1.8564e-05  Pa·s
k               0.026588    W/m·K
P               101.33      kPa
```
</details>

- **Datos:** `T` (seca), `Twb` (húmeda), `Tdp` (rocío), `HR` (%), `W` (kg de agua por kg de aire seco), `h` (kJ/kg a.s.) y `v` (m³/kg a.s.). Valen dos cualesquiera, salvo Twb con h o con v, y h con v.
- **«a.s.»** significa «por kg de aire seco», como en los diagramas psicrométricos.

### Procesos

Se calculan en la Hoja. El caudal sin unidad es kg/s de aire seco. Con unidad puede ser volumétrico, medido a la entrada: `10 [m^3/min]` o `3000 [m^3/h]`.

| Escribe | Calcula |
|---|---|
| `a = aire(T=30, HR=80)` | estado del aire húmedo |
| `proceso(a, aire(T=14, HR=100), 10 [m^3/min])` | balance entre dos estados cualesquiera |
| `sensible(a, 1, 40)` | calentamiento o enfriamiento sensible hasta 40 °C |
| `bateria(a, 1, 10, 0.1)` | batería de frío: ADP 10 °C y factor de bypass 0.1 |
| `humidificar(a, 1, HR=60)` | humidificación con vapor |
| `evaporativo(a, 1, efficiency=0.8)` | enfriamiento evaporativo (o `HR=90`) |
| `mezcla(a, 1, aire(T=14, HR=100), 2)` | mezcla adiabática de dos corrientes |
| `impulsion(aire(T=24, HR=50), 10, 3, 14)` | aire de impulsión a 14 °C para 10 kW sensibles y 3 kW latentes |
| `altitud(1500)` | presión atmosférica a 1500 m |

Por ejemplo, el ejemplo 14-8 de Çengel (aire a 30 °C y 80 % que sale saturado a 14 °C):

```console
$ sextant calc 'proceso(aire(T=30, HR=80), aire(T=14, HR=100), "10 m^3/min")'
Proceso
          entrada   salida
T         30        14        °C
HR        80        100       %
W         0.021676  0.010013  kg/kg a.s.
h         85.565    39.371    kJ/kg a.s.
T húmeda  27.091    14        °C
ṁ aire seco = 0.18761 kg/s   V entrada = 600 m³/h
Q sensible = -3.0771 kW   Q latente = -5.5893 kW   Q total = -8.5377 kW
agua = -7.8767 kg/h (condensada)   SHF = 0.35506
```

El signo indica el sentido: un Q negativo es calor retirado del aire, y un caudal de agua negativo es agua condensada. Si con una ADP y un factor de bypass dados la salida quedara sobresaturada (niebla), Sextant lo avisa en vez de dar un número sin sentido.

---

## Unidades

Las magnitudes físicas llevan unidades ([Pint](https://pint.readthedocs.io)). Puedes escribir el número solo (y se toma la unidad habitual) o con su unidad:

| Magnitud | Sin unidad | Con unidad |
|---|---|---|
| Temperatura | °C | `300C`, `573K`, `212F`, `-10 C` (`C` y `F` son grados, no culombios ni faradios) |
| Presión (Termo) | bar | `1MPa`, `101.325 kPa`, `1 atm`, `14.7 psi` |
| Presión (Psicro) | kPa | `95kPa`, `1 atm` |
| h, u | kJ/kg | `3051 kJ/kg` |
| s | kJ/kg·K | `7.12 kJ/kg·K` (todo lo que va tras la barra divide) |
| v | m³/kg | `0.258 m^3/kg` |
| Caudal (Psicro) | kg/s de aire seco | `10 m^3/min`, `3000 m^3/h`, `2 kg/s` |

También se admite la coma decimal: `2,5 bar`. En la Hoja, las unidades van entre corchetes (`P = 2.5 [bar]`), los resultados con unidades se pueden operar entre sí (`h1 - h2`) y se cambian de unidad con un corchete detrás: `h1 [Btu/lb]`.

---

## Cómo funciona por dentro

```mermaid
flowchart TB
    U(["Tú"]) --> CLI["<b>cli.py</b><br/>sextant calc · thermo · table · psychro"]
    U --> TUI["<b>tui/</b><br/>pestañas: Hoja, Termo, Psicro"]
    CLI --> EV["<b>evaluator.py</b><br/>Hoja y calc, con lista cerrada de funciones"]
    TUI --> EV
    CLI --> FMT["<b>format.py</b><br/>cómo se muestra cada resultado"]
    TUI --> FMT
    EV --> MOD
    TUI --> MOD
    subgraph MOD["modules/ · funciones puras, sin print ni interfaz"]
        PH["phasors"]
        SY["systems"]
        TH["thermo"]
        PS["psychro"]
        UN["units"]
    end
    PH --> L1[("cmath")]
    SY --> L2[("SymPy · NumPy")]
    TH --> L3[("CoolProp")]
    PS --> L3
    UN --> L4[("Pint")]
```

Las ideas que guían el código:

1. **Las matemáticas no se programan a mano.** Las hacen librerías probadas durante años: SymPy (simbólico), NumPy (numérico), CoolProp (propiedades termodinámicas) y Pint (unidades). Sextant es la capa de interfaz, los atajos y el formato.
2. **Cálculo y presentación separados.** Cada módulo de `modules/` es un archivo de funciones puras: reciben datos y devuelven resultados. La interfaz y la línea de comandos llaman a esas mismas funciones, así que cada cálculo está escrito una sola vez.
3. **Un módulo, una categoría.** Cada módulo declara su categoría (`CATEGORY`, y `CATEGORY_ORDER` para su posición) y sus funciones se usan desde la Hoja. El menú `Ctrl+F` genera sus formularios solo, a partir de la firma y la descripción de cada función. Termo y Psicro tienen además su propia pestaña (`TAB_NAME`), con el diagrama.
4. **Arranque rápido.** SymPy, CoolProp y Pint se importan la primera vez que hacen falta, no al abrir. La interfaz los precarga en segundo plano mientras empiezas a escribir. Hay tests que comprueban que una cuenta sencilla no carga SymPy y que importar los módulos no carga CoolProp ni Pint.
5. **Solo terminal y solo Python.** Sin navegador ni ventanas, y nada que compilar.

```
src/sextant/
├── cli.py              línea de comandos (Typer)
├── evaluator.py        expresiones: modo rápido o simbólico y atajos
├── sheet.py            Hoja: líneas, unidades entre corchetes, dependencias y archivos .sx
├── menu.py             menú de funciones (Ctrl+F) y autocompletado con Tab
├── solver.py           despeja la incógnita de una ecuación (sistemas en la v0.7)
├── format.py           salida: complejos en polar, tablas, unidades
├── tui/                interfaz (Textual): app, tema, Hoja, Termo, Psicro y visor de gráficas
└── modules/
    ├── phasors.py      complejos y fasores
    ├── systems.py      sistemas de ecuaciones
    ├── thermo.py       estados, saturación, campana y tablas (CoolProp)
    ├── psychro.py      aire húmedo, procesos y diagrama (CoolProp)
    ├── calculus.py     primitivas, integrales, límites; trapecios y Simpson
    ├── odes.py         EDOs: dsolve, Euler, Heun, punto medio y RK4
    ├── plot.py         gráficas 2D y 3D; exportar a PDF, SVG y PNG
    ├── stats.py        distribuciones, intervalos, contrastes y ajustes (SciPy)
    ├── naval.py        hidrostática con datos tabulados (Simpson y trapecios)
    └── units.py        unidades (Pint)
```

---

## Precisión: comprobado contra Çengel

Los tests comparan cada resultado con valores de las tablas y los ejemplos resueltos de Çengel. Algunos de ellos:

| Comprobación | Sextant | Libro |
|---|---|---|
| Agua a 1 MPa y 300 °C: h (tabla A-6) | 3051.6 kJ/kg | 3051.6 kJ/kg |
| Agua saturada a 10 bar: T (A-5) | 179.88 °C | 179.88 °C |
| Agua saturada a 100 °C: P (A-4) | 101.42 kPa | 101.42 kPa |
| Agua a 5 MPa y 20 °C: h (A-7) | 88.61 kJ/kg | 88.61 kJ/kg |
| R134a saturado a −10 °C: hg (A-11) | 244.52 kJ/kg | 244.51 kJ/kg |
| Batería de frío, ej. 14-8: agua condensada | 0.131 kg/min | 0.131 kg/min |
| Batería de frío, ej. 14-8: calor retirado | 512 kJ/min | 511 kJ/min |
| Mezcla de corrientes, ej. 14-10: T y HR | 18.9 °C, 89 % | 19.0 °C, 89 % |

Las pequeñas diferencias en psicrometría vienen de que Çengel trata el aire como gas ideal y CoolProp usa un modelo de gas real.

---

## Hoja de ruta

- [x] **v0.1** Caja de cálculo, complejos y fasores, sistemas de ecuaciones, interfaz con pestañas.
- [x] **v0.2** Termodinámica: 240 fluidos, diagramas T-s, p-h, P-v y h-s y tablas tipo Çengel.
- [x] **v0.3** Psicrometría: estados, procesos y diagrama psicrométrico.
- [x] **v0.4** Cálculo (primitivas, integrales impropias, límites) y EDOs: `dsolve` y Euler, Euler mejorado, RK2 y RK4 con su tabla de pasos; gráficas 2D y 3D exportables a PDF.
- [x] **v0.4.1** Sistemas de EDOs con Euler explícito, implícito y RK4.
- [x] **v0.4.2** La Hoja: cálculo por líneas con unidades entre corchetes y archivos `.sx`, en lugar de la caja Calc.
- [x] **v0.4.3** Diagramas de Termo y Psicro exportables a PDF, SVG o PNG para LaTeX, desde la Hoja, las pestañas y la CLI.
- [x] **v0.5** Matrices con sintaxis de MATLAB (`[2 1 -1; -3 -1 2]`), Gauss-Jordan paso a paso, estadística (normal, t, χ², F, intervalos y contrastes) y ajustes por mínimos cuadrados con su gráfica.
- [x] **v0.6** Arquitectura naval: trapecios y Simpson con datos tabulados e hidrostática (flotación, carena, KB, BM, KM y TPC).
- [x] **v0.7** Sistemas de ecuaciones en la Hoja con `Ctrl+R`, en cualquier orden y por bloques, como en EES: valores iniciales, límites, unidades comprobadas, incógnitas complejas y termo dentro de las ecuaciones; `sextant solve hoja.sx`.
- [x] **v0.7.1** Electricidad: `[VAr]`, `[F]` como faradio, unidades eléctricas simplificadas (`V/Ω` → A) y `conj`, `re`, `im`.
- [x] **v0.8** Interfaz: tres pestañas (Hoja, Termo y Psicro), menú de funciones con `Ctrl+F`, autocompletado con `Tab` y versión del formato en los `.sx`.
- [ ] **v0.9** Calidad y documentación: tests en Linux, macOS y Windows, fasores con unidades, README en inglés, hojas de ejemplo y validación frente a Çengel.
- [ ] **v1.0** Publicación en PyPI como `sextant-eng`.
- [ ] **v1.1** Tablas paramétricas en la Hoja, selección de materiales (índices de Ashby), gas ideal e interfaz en inglés y español.

Los métodos numéricos que se estudian en clase (Euler, RK4, Simpson, Gauss-Jordan…) se programarán a mano a propósito, para enseñar la tabla de pasos, y cada uno se comparará con la librería de referencia indicando el error.

---

## Desarrollo

```console
git clone https://github.com/Dacongan/sextant
cd sextant
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

- **Capturas del README:** se regeneran con `python docs/capturas.py`, que abre la app real y guarda cada pestaña en `docs/capturas/`.
- **Añadir un módulo:** mira [CONTRIBUTING.md](CONTRIBUTING.md).

---

## Créditos y licencia

Sextant se apoya en:

- [Textual](https://textual.textualize.io) y [textual-plotext](https://github.com/Textualize/textual-plotext) para la interfaz.
- [Typer](https://typer.tiangolo.com) y [Rich](https://rich.readthedocs.io) para la línea de comandos.
- [SymPy](https://www.sympy.org) y [NumPy](https://numpy.org) para el cálculo.
- [CoolProp](http://www.coolprop.org) para las propiedades termodinámicas. Bell, I. H., Wronski, J., Quoilin, S. y Lemort, V. (2014). *Pure and Pseudo-pure Fluid Thermophysical Property Evaluation and the Open-Source Thermophysical Property Library CoolProp*. Industrial & Engineering Chemistry Research, 53(6), 2498–2508.
- [Pint](https://pint.readthedocs.io) para las unidades.

Los valores de comprobación salen de Çengel, Y. A. y Boles, M. A., *Termodinámica*.

**Licencia MIT.** Hecho por David Conesa Pagán ([@Dacongan](https://github.com/Dacongan)).
