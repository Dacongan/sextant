# Cambios

Todos los cambios importantes de Sextant, de la versión más nueva a la más antigua. El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones, [Semantic Versioning](https://semver.org/lang/es/).

**Desde la v1.0**, cualquier cambio que rompa hojas `.sx` guardadas o que cambie el nombre de un atajo se anuncia aquí, en una sección «Incompatible», y sube la versión mayor (2.0, 3.0…). Antes de la v1.0, la interfaz y los atajos todavía podían cambiar entre versiones.

## [Sin publicar]

### Añadido
- **Ciclos termodinámicos**: `sextant solve rankine.sxt` resuelve un ciclo escrito con sus equipos y tuberías (turbina, compresor, bomba, caldera, recalentador, evaporador, condensador, enfriador y válvula), con fluido real o gas ideal, de cp variable o constante. Da cada estado, el trabajo y el calor de cada equipo, y el rendimiento o el EER y el COP. Si falta o sobra un dato dice cuál, avisa de lo imposible y busca una presión o una temperatura a partir del rendimiento, con todas las soluciones.
- Ejemplos nuevos: `rankine_recalentamiento.sxt`, `frigorifico.sxt` y `brayton.sxt`, con datos inventados.

### Cambiado
- **Si las unidades de un resultado se anulan, sale solo el número**: un COP se lee `4.1248` y no `4.1248 kJ/kW/s`, y `30 [kW]/(500 [W])` da `60` y no `0.06 kW/W`. El valor es el mismo. `mm/m`, `g/kg` y los factores de `convert` conservan su unidad.
- Una incógnita que es un argumento de `estado`, `agua`, `sat`, `gas_ideal` o `aire` ya no necesita siempre valor inicial: `estado('Water', P=P4, T=440).s = s1` da P4. Si no llega a la solución, lo pide con la unidad que toca.

### Corregido
- Esa misma incógnita, en un sistema, salía sin unidad: `P4 = 5.823` en lugar de `5.823 bar`.
- Una ecuación igualada a cero (`m*(h1 - h2) - W = 0 [kW]`) marcaba ⚠ con residuo 1 aunque estuviera bien resuelta. Ahora se compara con el tamaño de sus términos.

### In English

**Added**
- **Thermodynamic cycles**: `sextant solve rankine.sxt` solves a cycle written with its devices and pipes (turbine, compressor, pump, boiler, reheater, evaporator, condenser, cooler and valve), with a real fluid or an ideal gas, with variable or constant cp. It gives every state, the work and heat of each device, and the efficiency or the EER and the COP. If a datum is missing or there is one too many it says which, it warns about the impossible, and it searches for a pressure or a temperature from the efficiency, with every solution.
- New examples: `rankine_reheat.sxt`, `refrigeration.sxt` and `brayton.sxt`, with made-up data.

**Changed**
- **If the units of a result cancel out, only the number is shown**: a COP reads `4.1248` and not `4.1248 kJ/kW/s`, and `30 [kW]/(500 [W])` gives `60` and not `0.06 kW/W`. The value is the same. `mm/m`, `g/kg` and the factors from `convert` keep their unit.
- An unknown that is an argument of `state`, `water`, `sat`, `ideal_gas` or `air` no longer always needs an initial value: `state('Water', P=P4, T=440).s = s1` gives P4. If it does not reach the solution, it asks for one with the right unit.

**Fixed**
- That same unknown, in a system, came out without a unit: `P4 = 5.823` instead of `5.823 bar`.
- An equation set equal to zero (`m*(h1 - h2) - W = 0 [kW]`) was marked ⚠ with a residual of 1 even when it was solved properly. It is now compared with the size of its terms.

## [1.5.0] - 2027-01-01

**Estructuras**: dibujar vigas, pórticos y arcos en la terminal y sacarlos en LaTeX.

> **Lo que conviene saber antes de actualizar:**
>
> - **El editor dibuja; no calcula pórticos ni arcos.** Lo que se resuelve son las vigas rectas y horizontales, al enviarlas a la Hoja.
> - Las hojas y los circuitos que ya tienes dan lo mismo que antes.

### Añadido
- **Editor de estructuras** (`Ctrl+P` → Estructuras, `sextant structures` o `sextant viga.sxe`): se dibujan vigas, pórticos y arcos con el ratón o el teclado, con sus apoyos, rótulas, cargas, momentos y cotas. Se copia el código TikZ (`Ctrl+L`), se guarda el `.tex` (`Ctrl+E`) o se abre el PDF (`p`).
- En el editor, el cursor se engancha a las barras, también a sus tercios y a su centro; al mover un nudo se mueven todas sus barras, y lo que está en una barra va con ella. `L` pone las cotas que faltan. Tiene copia de recuperación, como la Hoja y los circuitos.
- **De dibujar una viga a resolverla**: en el editor de estructuras, `h` envía una viga recta a la Hoja como `viga(...)`, con sus datos, sus medidas y sus signos. Las letras sin número quedan listas para darles su valor.
- **Estructuras en LaTeX**: `sextant latex viga.sxe` dibuja una viga, un pórtico o un arco con sus apoyos, rótulas, cargas, momentos y cotas, y con el criterio de signos en una leyenda. Los textos, las cotas y las cargas se colocan solos sin pisarse. Solo lo dibuja: no lo resuelve.
- El código sale en TikZ suelto o, con `--macros`, con las de `sextant_estructuras.sty`, que se copia junto al `.tex`. Si ya hay uno distinto, pregunta antes de cambiarlo.
- Archivos `.sxe`, con una escala opcional (`1 cm = 2 m`): con ella, las cotas salen con su número, y avisa de las escritas que no cuadran.
- Lo que está mal puesto (un apoyo suelto, una rótula en el aire, una carga que no toca ninguna barra) da un error con el nombre del elemento.
- Ejemplos nuevos: `viga.sxe`, `portico.sxe` y `arco.sxe`, con datos inventados.
- **La documentación, rehecha para aprender a usarlo**: primeros pasos, cinco tutoriales (ciclo Rankine, circuito en alterna, viga, datos de laboratorio e informe en LaTeX), dudas frecuentes y una chuleta. Cada función del manual lleva las ecuaciones que usa.

### In English

**Structures**: draw beams, frames and arches in the terminal and take them to LaTeX.

> **Worth knowing before you update:**
>
> - **The editor draws; it does not calculate frames or arches.** What gets solved are straight, horizontal beams, when you send them to the Sheet.
> - The sheets and circuits you already have give the same as before.

**Added**
- **Structure editor** (`Ctrl+P` → Structures, `sextant structures` or `sextant beam.sxe`): draw beams, frames and arches with the mouse or the keyboard, with their supports, hinges, loads, moments and dimensions. Copy the TikZ code (`Ctrl+L`), save the `.tex` (`Ctrl+E`) or open the PDF (`p`).
- In the editor, the cursor snaps to the bars, also to their thirds and middle; moving a joint moves all its bars, and what is on a bar goes with it. `L` adds the missing dimensions. It keeps a recovery copy, like the Sheet and the circuits.
- **From drawing a beam to solving it**: in the structure editor, `h` sends a straight beam to the Sheet as `beam(...)`, with its data, sizes and signs. Letters without a number are left ready for their value.
- **Structures in LaTeX**: `sextant latex beam.sxe` draws a beam, a frame or an arch with its supports, hinges, loads, moments and dimensions, and with the sign convention in a legend. Texts, dimensions and loads place themselves without overlapping. It only draws it: it does not solve it.
- The code comes as loose TikZ or, with `--macros`, with those of `sextant_estructuras.sty`, which is copied next to the `.tex`. If there is already a different one, it asks before replacing it.
- `.sxe` files, with an optional scale (`1 cm = 2 m`): with it, dimensions come out with their number, and it warns about the written ones that do not match.
- Whatever is badly placed (a loose support, a hinge in the air, a load that touches no bar) gives an error with the name of the element.
- New examples: `beam.sxe`, `frame.sxe` and `arch.sxe`, with made-up data.
- **Documentation redone for learning**: first steps, five tutorials (Rankine cycle, AC circuit, beam, laboratory data and a LaTeX report), common questions and a cheat sheet. The manual shows the equations each function uses.

## [1.4.0] - 2027-01-01

**Resistencia**: secciones, vigas, tensiones y pandeo, con sus pasos y en LaTeX.

> **Lo que conviene saber antes de actualizar:**
>
> - **Hace falta SymPy 1.14** o posterior, que trae las rótulas de las vigas. `pipx upgrade sextant-eng` lo instala solo; si tienes Sextant en un entorno tuyo con un SymPy anterior, `pip` lo sube.
> - **Una viga con sección enseña también «σ_VM máx»**, la mayor tensión de Von Mises, con el punto en el que está. En una viga corta puede ser mayor que «σ máx» y no estar en la fibra extrema, sino en la unión del alma con el ala: la seguridad que manda es la menor de las dos.
> - Las hojas que ya tienes dan lo mismo que antes.

### Añadido
- **Secciones de vigas**: `seccion(rectangulo(12 [cm], 1 [cm]), rectangulo(0.5 [cm], 19 [cm]))` da el área, el centroide, I_z, I_y, I_zy, los ejes principales, los módulos resistentes y los radios de giro. Dibuja la sección con sus ejes y enseña la tabla de Steiner, también en LaTeX, con el dibujo acotado. Piezas: `rectangulo`, `circulo`, `tubo`, `triangulo`, `poligono`, `perfil_I` y `perfil_U`, con sus radios de acuerdo, giros y huecos.
- `s.Q(y)`: el momento estático de la parte de encima de una fibra y el ancho en ella, con los dos anchos donde cambia de golpe.
- `perfil('IPE 300')` lee tus perfiles de un CSV tuyo, `perfiles.csv`. Con un IPN o un UPN, o si no se sabe si las alas son inclinadas, avisa en la línea: con alas de espesor constante, I_y sale entre un 15 y un 18 % por encima.
- **Vigas**: `viga(8 [m], empotrado(0 [m]), apoyo(8 [m]), repartida(5 [kN/m]))` da las reacciones, las leyes de N, V y M por tramos y sus máximos, con los pasos en pantalla y en LaTeX. También hiperestáticas, quitando vínculos y con compatibilidad, y con rótulas. Con `seccion=s` da además σ, τ y el flujo rasante, y con `E`, los giros y la flecha.
- `plot(v)` dibuja los diagramas de una viga, con el flector positivo hacia abajo, y los exporta a PDF, SVG o PNG. En LaTeX, si tienes `resistencia_macros.sty`, la viga y sus diagramas salen con esas macros.
- **Tensiones en un punto**: `mohr(80 [MPa], -20 [MPa], 30 [MPa])` da las tensiones principales, la τ máxima del plano y la absoluta, Von Mises y Tresca, con los pasos. Dibuja el círculo de Mohr y el cuadradito girado, en la terminal, al exportar y en LaTeX. `m.plano(25)` da σ y τ en un plano inclinado, con τ en los dos convenios de signo: el del círculo y el de τ_xy.
- `v.mohr(x, y)`: el estado de un punto de una viga. Sin datos, el de mayor Von Mises, que también sale en la tabla de la viga con su seguridad.
- **Pandeo**: `pandeo(s, 4 [m], 210 [GPa], 275 [MPa], apoyos='empotrada-libre')` da la esbeltez, la carga de Euler y, donde Euler no vale, la de Johnson-Ostenfeld, en los dos planos. Con `curva='a'`, también la resistencia del Eurocódigo 3. `plot(p)` dibuja la curva σ–λ con la barra marcada.
- Ejemplos nuevos: `viga_armada.sx`, `vigas.sx` y `tensiones.sx`, con datos inventados.

### Cambiado
- Hace falta SymPy 1.14 o posterior, que trae las rótulas de las vigas.

### In English

**Strength of materials**: cross-sections, beams, stresses and buckling, with their steps and in LaTeX.

> **Worth knowing before you update:**
>
> - **SymPy 1.14 or later is needed**, which brings the hinges of the beams. `pipx upgrade sextant-eng` installs it by itself; if you have Sextant in an environment of your own with an older SymPy, `pip` upgrades it.
> - **A beam with a section also shows “max σ_VM”**, the largest Von Mises stress, with the point where it is. In a short beam it can be larger than “max σ” and lie not at the extreme fibre but where the web meets the flange: the safety factor that governs is the smaller of the two.
> - The sheets you already have give the same as before.

**Added**
- **Beam sections**: `section(rectangle(12 [cm], 1 [cm]), rectangle(0.5 [cm], 19 [cm]))` gives the area, the centroid, I_z, I_y, I_zy, the principal axes, the section moduli and the radii of gyration. It draws the section with its axes and shows the Steiner table, also in LaTeX, with a dimensioned drawing. Pieces: `rectangle`, `circle`, `tube`, `triangle`, `polygon`, `profile_I` and `profile_U`, with their fillet radii, rotations and holes.
- `s.Q(y)`: the first moment of the part above a fibre and the width at it, with both widths where it changes suddenly.
- `profile('IPE 300')` reads your profiles from a CSV of your own, `profiles.csv`. With an IPN or a UPN, or if it is not known whether the flanges are tapered, it warns on the line: with flanges of constant thickness, I_y comes out between 15 and 18 % above.
- **Beams**: `beam(8 [m], fixed(0 [m]), support(8 [m]), distributed(5 [kN/m]))` gives the reactions, N, V and M in each stretch and their largest values, with the steps on screen and in LaTeX. Also statically indeterminate ones, by removing constraints and imposing compatibility, and with hinges. With `section=s` it also gives σ, τ and the shear flow, and with `E`, the slopes and the deflection.
- `plot(v)` draws the diagrams of a beam, with positive bending moments downwards, and exports them to PDF, SVG or PNG. In LaTeX, if you have `resistencia_macros.sty`, the beam and its diagrams use those macros.
- **Stresses at a point**: `mohr(80 [MPa], -20 [MPa], 30 [MPa])` gives the principal stresses, the in-plane and the absolute maximum τ, Von Mises and Tresca, with the steps. It draws Mohr's circle and the turned element, in the terminal, when exporting and in LaTeX. `m.plane(25)` gives σ and τ on an inclined plane, with τ in both sign conventions: the one of the circle and the one of τ_xy.
- `v.mohr(x, y)`: the state at a point of a beam. Without data, the one with the largest Von Mises stress, which is also in the table of the beam with its safety factor.
- **Buckling**: `buckling(s, 4 [m], 210 [GPa], 275 [MPa], supports='fixed-free')` gives the slenderness, the Euler load and, where Euler is not valid, the Johnson-Ostenfeld one, in both planes. With `curve='a'`, also the Eurocode 3 resistance. `plot(p)` draws the σ–λ curve with the bar marked.
- New examples: `plate_girder.sx`, `beams.sx` and `stresses.sx`, with made-up data.

**Changed**
- SymPy 1.14 or later is needed, which brings the hinges of the beams.

## [1.3.0] - 2026-12-31

> **Antes de actualizar, cuatro cosas cambian en las hojas que ya tienes:**
>
> - **`[1, 2]*2` da `[2, 4]`**, y no `[1, 2, 1, 2]`. `[1, 2] + [3, 4]` da `[4, 6]`. Si una hoja contaba con lo de antes, cámbiala.
> - **La incertidumbre sale con 1 cifra**: `1058 ± 28 W` pasa a `1060 ± 30 W`. Solo cambia lo que se ve. Con `Ctrl+P` → *Incertidumbre con 2 cifras* vuelve lo de antes.
> - **Las columnas con huecos ya no dan `nan`**: en su sitio sale «—», y una cuenta que necesita todos los datos, como `media`, dice qué filas faltan.
> - **El tema por defecto es otro**, neutro. El verde se elige en `Ctrl+P` → *Tema* → `sextant-verde`.

### Añadido
- **Informes en LaTeX**: `sextant informe hojas/` exporta a un solo `sextant.tex` los valores, las tablas y las gráficas de tus hojas. En el documento, `\sx{P}` escribe el valor de `P` con su ± y su unidad; `\sxtabla`, una tabla; `\sxgrafica`, una gráfica, y `\sx[ecuacion]{f}`, la ecuación de un ajuste. Un nombre que no existe da error al compilar. Solo se exporta lo que ha cambiado, y `--check` dice si falta algo por exportar. Hay un informe de ejemplo en `examples/informe/`.
- **Trifásica**: `trifasica(400 [V], [Z_R, Z_S, Z_T])` resuelve una carga en estrella, con o sin neutro, o en triángulo, equilibrada o no. Tensiones, corrientes y potencias como fasores, con sus pasos, también en LaTeX. Secuencia directa o inversa, U_ST o U_RS a 0° e impedancia de la línea. Circuito de ejemplo: `trifasica.sxc`.
- `compensar` da los condensadores, en triángulo y en estrella, para llegar a un cos φ, y vuelve a resolver el circuito con ellos puestos para comprobarlo. Avisa si la carga es desequilibrada o si pasa a ser capacitiva.
- Transformada de Laplace directa e inversa en la Hoja: `laplace(exp(-2*t)*sin(3*t))` dice qué propiedad da cada sumando, y `laplace_inversa(...)`, sus fracciones simples. Con escalones, impulsos, retardos y parámetros. Los pasos salen también en LaTeX.
- `binomial`, `poisson` y `exponencial`, con sus probabilidades, su media y su varianza, y `anova`, el ANOVA de un factor. Enseñan las cuentas, también en LaTeX.
- **Columnas de datos** con unidades e incertidumbre: con `V = [1.02, 2.05] ± 0.02 [V]`, `R = V/I` se calcula fila a fila. Un CSV con las cabeceras `V [V]` y `u(V) [V]` las trae ya puestas. `media` y `desviacion`.
- **La incertidumbre del aparato**, igual en todas las filas: `± 0.02 ± comun(0.01)`, o `u_comun(V)` en un CSV. La media no la reduce y una resta entre filas la cancela.
- `± 1 [%] [V]`: un tanto por ciento de cada valor, con la unidad de la medida detrás.
- **Ajustes con unidades**: cada parámetro sale con la suya y se usa como `f.m`. `ponderado=True` pondera con 1/u². El error típico y lo que sale de propagar las barras van aparte, cada uno con su nombre, y `f.m` lleva el mayor de los dos.
- `plot(I, V, f)` dibuja los datos con sus barras de error y la recta del ajuste, en la terminal y al exportar. La leyenda lleva los nombres de las columnas y los coeficientes redondeados según su incertidumbre: `V = 10.0·I + 0.01`.
- **Coma decimal en las gráficas exportadas**: con `Ctrl+P` para todas, o en una con `file='g.pdf coma'`. Por defecto siguen con punto.
- `tabla_datos(V, I, R)`: la tabla de los datos, en pantalla y en LaTeX.
- En LaTeX, un ajuste sale con la tabla de sus parámetros, y su ecuación, con los nombres y las unidades de las columnas: V = (10.0 ± 0.1) Ω · I + (0.01 ± 0.03) V. Cada ± es el mismo que el de `f.m` y `f.b`.
- Ejemplo nuevo: `ley_de_ohm.sx`, con datos inventados.

### Cambiado
- **Tema nuevo por defecto, neutro**: texto gris claro sobre un fondo casi negro, con lo activo en ámbar. El verde cansaba la vista tras muchas horas; sigue en `Ctrl+P` → *Tema* → `sextant-verde`. Si tenías elegido otro tema, no cambia.
- **Todos los textos se leen**, también los tenues: contraste de 4,5 a 1 o más con su fondo en los dos temas de Sextant. El gris del verde se quedaba en 3,9.
- **Cada curva lleva su símbolo** encima y en la leyenda cuando hay varias, también en `sextant calc`, donde antes no se distinguían. Los colores del tema nuevo se distinguen con daltonismo. En los orbitales, el signo de ψ se ve también con + y −.
- **La incertidumbre se enseña con 1 cifra**, y no con 2, en la Hoja, los ajustes, las tablas y LaTeX: `1058 ± 28 W` pasa a `1060 ± 30 W`. Cambia lo que se ve en las hojas que ya tienes, no lo que se calcula. Con `Ctrl+P` se vuelve a 2 cifras.
- En un ajuste, cada parámetro y su error típico salen juntos y redondeados: `9.95 ± 0.09`. Fuera de él, `f.m` lleva también su ±, aunque los datos no lo tengan.

### Corregido
- **`[1, 2]*2` da `[2, 4]` y `[1, 2] + [3, 4]` da `[4, 6]`.** Antes, como en Python, repetía o unía las listas, y el resultado parecía bueno sin serlo. Si una hoja tuya contaba con lo de antes, cámbiala.
- **Un hueco de una columna sigue siendo un hueco** en las cuentas: `V*2` da «—» en esa fila, y no `nan`. `media(V)` no da un número a medias: dice qué filas faltan.
- **Un complejo con su unidad dentro de una llamada o de una lista**: `f(8+6j [ohm])` es un solo valor. Antes el corchete iba solo con `6j` y daba un error de unidades.
- Ningún mensaje dice ya «dimensionless»: las cantidades salen como se escriben, «30 kW» y no «30 kilowatt».
- Si a una función le faltan o le sobran datos, el error los llama por su nombre en la Hoja. En `trifasica` y `compensar` enseña, además, una llamada bien escrita.
- Con unidades que no cuadran, `Ctrl+R` decía «adimensional frente a adimensional». Ahora dice cuáles son, «m frente a sin unidad», y con temperaturas enseña cómo sumar grados: `T + (5 [ΔC])`.
- Editor de circuitos: con las tensiones o las corrientes sobre el dibujo (`d`), cada valor queda siempre más cerca de su elemento que de cualquier otro. Antes, el de una bobina podía salir junto al condensador de al lado y parecer suyo. El que no cabe así no se escribe, y se dice cuántos faltan.

### In English

> **Before you update, four things change in the sheets you already have:**
>
> - **`[1, 2]*2` gives `[2, 4]`**, not `[1, 2, 1, 2]`. `[1, 2] + [3, 4]` gives `[4, 6]`. If a sheet relied on that, change it.
> - **The uncertainty is shown with 1 digit**: `1058 ± 28 W` becomes `1060 ± 30 W`. Only what you see changes. `Ctrl+P` → *Uncertainty with 2 digits* brings it back.
> - **Columns with gaps no longer give `nan`**: "—" appears in their place, and a calculation that needs every value, such as `mean`, says which rows are missing.
> - **The default theme is a different one**, neutral. The green one is in `Ctrl+P` → *Theme* → `sextant-verde`.

**Added**
- **Reports in LaTeX**: `sextant report sheets/` exports the values, tables and plots of your sheets to a single `sextant.tex`. In the document, `\sx{P}` writes the value of `P` with its ± and its unit; `\sxtable`, a table; `\sxplot`, a plot, and `\sx[equation]{f}`, the equation of a fit. A name that does not exist gives an error when compiling. Only what has changed is exported, and `--check` says if anything is left to export. There is an example report in `examples/en/report/`.
- **Three-phase**: `three_phase(400 [V], [Z_R, Z_S, Z_T])` solves a star load, with or without neutral, or a delta one, balanced or not. Voltages, currents and powers as phasors, with their steps, also in LaTeX. Direct or inverse sequence, U_ST or U_RS at 0° and line impedance. Example circuit: `three_phase.sxc`.
- `compensate` gives the capacitors, in delta and in star, to reach a power factor, and solves the circuit again with them connected to check it. It warns if the load is unbalanced or becomes leading.
- `binomial`, `poisson` and `exponential`, with their probabilities, mean and variance, and `anova`, the one-way ANOVA. They show the working, also in LaTeX.
- Laplace transform and its inverse in the Sheet: `laplace(exp(-2*t)*sin(3*t))` says which property gives each term, and `inverse_laplace(...)`, its partial fractions. With steps, impulses, delays and parameters. The steps are also exported to LaTeX.
- **Columns of data** with units and uncertainty: with `V = [1.02, 2.05] ± 0.02 [V]`, `R = V/I` is calculated row by row. A CSV with the headers `V [V]` and `u(V) [V]` already brings them. `mean` and `stdev`.
- **The uncertainty of the instrument**, the same in every row: `± 0.02 ± common(0.01)`, or `u_common(V)` in a CSV. The mean does not reduce it and a difference between rows cancels it.
- `± 1 [%] [V]`: a percentage of each value, followed by the unit of the measurement.
- **Fits with units**: each parameter comes out with its own and is used as `f.m`. `weighted=True` weights with 1/u². The standard error and what comes from propagating the bars go apart, each with its name, and `f.m` carries the larger of the two.
- `plot(I, V, f)` draws the data with their error bars and the fitted line, in the terminal and when exporting. The legend has the names of the columns and the coefficients rounded to their uncertainty: `V = 10.0·I + 0.01`.
- **Decimal comma in exported plots**: with `Ctrl+P` for all of them, or in one with `file='g.pdf comma'`. By default they still have a point.
- `data_table(V, I, R)`: the table of the data, on screen and in LaTeX.
- In LaTeX, a fit comes out with the table of its parameters, and its equation, with the names and units of the columns: V = (10.0 ± 0.1) Ω · I + (0.01 ± 0.03) V. Each ± is the same as that of `f.m` and `f.b`.
- New example: `ohms_law.sx`, with made-up data.

**Changed**
- **New default theme, a neutral one**: light gray text on an almost black background, with what is active in amber. Green tired the eyes after many hours; it is still in `Ctrl+P` → *Theme* → `sextant-verde`. If you had chosen another theme, it does not change.
- **All text can be read**, dim text too: a contrast of 4.5 to 1 or more with its background in both Sextant themes. The gray of the green theme was at 3.9.
- **Each curve has its symbol** on it and in the legend when there are several, also in `sextant calc`, where they could not be told apart before. The colors of the new theme can be told apart with color blindness. In orbitals, the sign of ψ is also shown with + and −.
- **The uncertainty is shown with 1 digit** instead of 2, in the Sheet, the fits, the tables and LaTeX: `1058 ± 28 W` becomes `1060 ± 30 W`. It changes what you see in the sheets you already have, not what is calculated. `Ctrl+P` brings back 2 digits.
- In a fit, each parameter and its standard error come out together and rounded: `9.95 ± 0.09`. Outside it, `f.m` carries its ± too, even if the data have none.

**Fixed**
- **`[1, 2]*2` gives `[2, 4]` and `[1, 2] + [3, 4]` gives `[4, 6]`.** Before, as in Python, it repeated or joined the lists, and the result looked right without being so. If one of your sheets relied on that, change it.
- **A gap in a column is still a gap** in calculations: `V*2` gives "—" in that row, not `nan`. `mean(V)` does not give a partial number: it says which rows are missing.
- **A complex number with its unit inside a call or a list**: `f(8+6j [ohm])` is a single value. Before, the bracket only took `6j` and gave a unit error.
- No message says "dimensionless" any more: quantities are written the usual way, "30 kW" and not "30 kilowatt".
- If a function has too little or too much data, the error calls it by its name in the Sheet. In `three_phase` and `compensate` it also shows a call that works.
- With units that do not match, `Ctrl+R` said "dimensionless versus dimensionless". Now it says which ones they are, "m versus no unit", and with temperatures it shows how to add degrees: `T + (5 [ΔC])`.
- Circuit editor: with the voltages or currents on the drawing (`d`), each value is always closer to its own element than to any other. Before, the value of an inductor could end up next to the capacitor beside it and look like its own. A value that doesn't fit that way is left out, and the number left out is shown.

## [1.2.0] - 2026-12-27

> **Importante: si has hecho ajustes con un CSV con celdas vacías, repítelos.** Hasta la v1.1.0, si a una columna le faltaban celdas en medio, los valores de debajo subían un puesto y el ajuste emparejaba datos de filas distintas, sin avisar. Lo mismo vale para cualquier otra cuenta que use a la vez dos columnas de un CSV así.

### Añadido
- Editor de circuitos en `Ctrl+P` → *Circuitos* o con `sextant circuits`: con una paleta de elementos y sus propiedades al lado. Se maneja entero con el ratón o con el teclado. Al mover, girar o reflejar (`y`), los cables se estiran y nada se desconecta: un cambio que soltara o uniera algo que no toca no se hace, y dice qué. Se pueden elegir varios elementos para moverlos, girarlos, duplicarlos o borrarlos juntos, y girar uno a un ángulo exacto.
- 60 elementos: conexiones, tierras y alimentaciones, pasivos (también potenciómetro, bobinas acopladas y transformador, con sus puntos de polaridad), fuentes independientes y dependientes, contactos, aparatos de medida, lámpara, motor y semiconductores: diodos, tiristor, triac, transistores y amplificador operacional (estos solo se dibujan). `/` los busca por su nombre.
- El circuito sale en código circuitikz (1.4.6 o posterior): `Ctrl+L` lo copia, `Ctrl+E` lo guarda en un `.tex` y `p` abre una vista previa en PDF si hay LaTeX instalado.
- `Ctrl+R` en el editor resuelve el circuito, en continua o en alterna con fasores en valor eficaz, por análisis nodal modificado: tensiones de los nudos, y tensión, corriente, S, P y Q de cada elemento, diciendo si las absorbe o las cede. Enseña el balance de potencias y los pasos: corrientes de cada nudo, ecuaciones de las fuentes de tensión, matriz y solución. f [Hz] y ω [rad/s] van en casillas distintas. Si no hay una solución única, dice qué nudo o qué elementos lo causan.
- Desde los resultados: equivalente de Thévenin y de Norton de una carga o entre dos nudos, con sus pasos y sus dibujos (`t`); tensiones y corrientes sobre el dibujo (`d`); los datos y las ecuaciones, a la Hoja (`h`), y todo a LaTeX (`Ctrl+E`).
- Hallar un valor del circuito: se escribe `?` en el elemento y un dato en otro, como `U_R = 12 [V]`. Si hay dos soluciones, salen las dos, y si el dato no basta con las cifras que lleva, lo dice.
- Circuitos de ejemplo: `dos_mallas.sxc`, `fasores.sxc` y `thevenin.sxc`.
- Archivos `.sxc` para los circuitos, con copia de recuperación. Uno dañado o de un formato más nuevo no se abre ni se sobrescribe sin preguntar.

### Corregido
- `columnas`: si a un CSV le faltan celdas en medio de una columna, los datos ya no cambian de fila (mira el aviso de arriba). Cada dato sigue en su fila, avisa de qué filas tienen huecos y los ajustes y sus gráficas usan solo las filas completas.
- Pantalla naval: salir justo después de cambiar un dato podía cerrar Sextant.
- El pie de teclas ya no se corta, y la firma no lo tapa: si las teclas no caben en un renglón, ocupan dos. En la pantalla naval, si tampoco caben en dos, las menos usadas quedan en `Ctrl+P` → *Teclas*.

### In English

> **Important: if you made fits from a CSV with empty cells, do them again.** Up to v1.1.0, if a column had missing cells in the middle, the values below moved up one place and the fit paired data from different rows, without any warning. The same goes for any other calculation that uses two columns of such a CSV together.

**Added**
- Circuit editor in `Ctrl+P` → *Circuits* or with `sextant circuits`: with a palette of elements and their properties beside it. Everything can be done with the mouse or with the keyboard. When moving, rotating or mirroring (`y`), wires stretch and nothing disconnects: a change that would disconnect or join anything it should not is not made, and it says what. Several elements can be picked to move, rotate, duplicate or delete them together, and one can be turned to an exact angle.
- 60 elements: connections, grounds and supplies, passive ones (also potentiometer, coupled inductors and transformer, with their polarity dots), independent and dependent sources, contacts, meters, lamp, motor and semiconductors: diodes, thyristor, triac, transistors and operational amplifier (these are only drawn). `/` finds them by name.
- The circuit comes out as circuitikz code (1.4.6 or later): `Ctrl+L` copies it, `Ctrl+E` saves it to a `.tex` and `p` opens a PDF preview if LaTeX is installed.
- `Ctrl+R` in the editor solves the circuit, in DC or in AC with RMS phasors, by modified nodal analysis: node voltages, and voltage, current, S, P and Q of each element, saying whether it absorbs or delivers them. It shows the power balance and the steps: currents at each node, equations of the voltage sources, matrix and solution. f [Hz] and ω [rad/s] have separate boxes. If there is no unique solution, it says which node or which elements cause it.
- From the results: Thévenin and Norton equivalent of a load or between two nodes, with its steps and drawings (`t`); voltages and currents on the drawing (`d`); the data and the equations to the Sheet (`h`), and everything to LaTeX (`Ctrl+E`).
- Finding a value of the circuit: type `?` in the element and a given value in another, such as `U_R = 12 [V]`. If there are two solutions, both are shown, and if the given value is not enough with the digits it has, it says so.
- Example circuits: `two_meshes.sxc`, `phasors.sxc` and `thevenin.sxc`.
- `.sxc` files for circuits, with a recovery copy. A damaged one, or one from a newer format, is not opened or overwritten without asking.

**Fixed**
- `columns`: if a CSV has missing cells in the middle of a column, the data no longer change rows (see the notice above). Each value stays in its row, it says which rows have gaps, and the fits and their plots use only the complete rows.
- Naval screen: leaving it right after changing a value could close Sextant.
- The key bar at the bottom is no longer cut off, and the signature does not cover it: if the keys do not fit on one line, they take two. In the naval screen, if two are not enough either, the least used ones stay in `Ctrl+P` → *Keys*.

## [1.1.0] - 2026-12-25

### Añadido
- Incertidumbres en la Hoja: `V = 230 ± 2 [V]` (o `+/-`, y también `230 [V] ± 1 [%]`). Se propagan a lo que dependa de ese dato, al escribir, con `Ctrl+R` y con `sextant solve`: `P = 1058 ± 28 W`. El panel de abajo dice cuánto aporta cada dato, y un aviso (⚠) sale cuando la incertidumbre es solo orientativa.
- Exportar la hoja a LaTeX con `Ctrl+L` o `sextant latex hoja.sx`, como fragmento para `\input` o como documento completo (`--document`): cada fórmula como se escribió, con su resultado y su unidad, la solución de `Ctrl+R` en una tabla y las gráficas en PDF. No sobrescribe nada sin preguntar (en la terminal, `--force`).
- Hoja de ejemplo `ensayo_bomba.sx`: rendimiento de una bomba con la incertidumbre de cada medida.
- Curva GZ a grandes ángulos: `curva_gz(Y, hx=8 [m], hz=1.5 [m], T=6 [m], kg=6.2 [m])`, desde la cartilla hasta la cubierta y con desplazamiento constante. Da el GZ máximo, el ángulo de anulación, las áreas bajo la curva y los criterios generales de la OMI (MSC.267(85)). `diagrama_gz(G)` la dibuja y la exporta.
- Hoja de ejemplo `estabilidad.sx`: curva GZ de un buque, también con GM negativo.

### Cambiado
- Las hojas con `±` se guardan con la versión 2 del formato `.sx`, y Sextant 1.0.1 y anteriores avisan al abrirlas. Las demás siguen con la 1.

### In English

**Added**
- Uncertainties in the Sheet: `V = 230 ± 2 [V]` (or `+/-`, and also `230 [V] ± 1 [%]`). They are propagated to whatever depends on that value, while typing, with `Ctrl+R` and with `sextant solve`: `P = 1058 ± 28 W`. The panel below says what each value contributes, and a warning (⚠) appears when the uncertainty is only approximate.
- Exporting the sheet to LaTeX with `Ctrl+L` or `sextant latex sheet.sx`, as a fragment for `\input` or as a complete document (`--document`): each formula as it was written, with its result and unit, the `Ctrl+R` solution in a table and the plots as PDF. Nothing is overwritten without asking (in the terminal, `--force`).
- Example sheet `pump_test.sx`: efficiency of a pump with the uncertainty of each measurement.
- GZ curve at large angles: `gz_curve(Y, hx=8 [m], hz=1.5 [m], T=6 [m], kg=6.2 [m])`, from the table of offsets up to the deck and at constant displacement. It gives the maximum GZ, the angle of vanishing stability, the areas under the curve and the general IMO criteria (MSC.267(85)). `gz_diagram(G)` plots and exports it.
- Example sheet `stability.sx`: GZ curve of a ship, also with negative GM.

**Changed**
- Sheets with `±` are saved with version 2 of the `.sx` format, and Sextant 1.0.1 and earlier warn when opening them. The others stay with version 1.

## [1.0.1] - 2026-12-25

### Añadido
- Copia de recuperación de la Hoja mientras hay cambios sin guardar. Si Sextant se cierra de golpe, la próxima vez ofrece recuperarla, y avisa si el archivo original ha cambiado después. Las copias están en `~/.config/sextant/recovery/` y se borran al guardar o descartar.

### Corregido
- Salir con cambios sin guardar (`Ctrl+Q`, o *Salir* en `Ctrl+P`) los perdía sin avisar. Ahora pregunta si guardar, salir sin guardar o cancelar.
- `Ctrl+O` con cambios sin guardar pregunta también, en lugar de perderlos.
- Guardar una hoja nueva con el nombre de un archivo que ya existe lo sobrescribía sin preguntar.
- Una hoja con saltos de página u otros saltos de línea poco comunes salía con cambios sin guardar nada más abrirla.
- Cambiar de herramienta con el visor de gráficas abierto podía cerrar Sextant con un error.

### In English

**Added**
- Recovery copy of the Sheet while there are unsaved changes. If Sextant closes abruptly, it offers to recover it the next time, and warns if the original file has changed since then. The copies are in `~/.config/sextant/recovery/` and are deleted when you save or discard.

**Fixed**
- Quitting with unsaved changes (`Ctrl+Q`, or *Quit* in `Ctrl+P`) lost them without warning. Now it asks whether to save, quit without saving or cancel.
- `Ctrl+O` with unsaved changes also asks, instead of losing them.
- Saving a new sheet with the name of an existing file overwrote it without asking.
- A sheet with page breaks or other unusual line breaks showed unsaved changes as soon as it was opened.
- Switching tools with the plot viewer open could close Sextant with an error.

## [1.0.0] - 2026-12-24

### Añadido
- Sextant se instala desde PyPI con `pipx install sextant-eng`. Los comandos siguen siendo `sextant` y `sx`. Si lo instalaste desde GitHub, quita antes la versión anterior con `pipx uninstall sextant`.
- Las hojas de ejemplo van dentro del paquete.
- `CITATION.cff`, con los datos para citar Sextant.

### Cambiado
- **Congelación de funciones.** Desde la v1.0 solo se añade algo nuevo si lo pide una asignatura o un usuario.
- La validación compara ahora con el NIST Chemistry WebBook, que es público, en lugar de con Çengel. Cada valor lleva la URL exacta de su consulta, y el gas ideal se comprueba con nitrógeno.

### Corregido
- Si falta matplotlib al exportar una gráfica, el mensaje da un comando que sirve en cualquier ordenador: `pipx install --force sextant-eng`.
- En Windows, guardar la salida en un archivo o pasarla a otro programa (`sextant thermo ... > salida.txt`) ya no falla con símbolos como γ, ρ o ∠: la salida va siempre en UTF-8.

### In English

**Added**
- Sextant is installed from PyPI with `pipx install sextant-eng`. The commands are still `sextant` and `sx`. If you installed it from GitHub, first remove the previous version with `pipx uninstall sextant`.
- The example sheets are inside the package.
- `CITATION.cff`, with the data to cite Sextant.

**Changed**
- **Feature freeze.** From v1.0 on, something new is added only if a course or a user asks for it.
- Validation now compares with the NIST Chemistry WebBook, which is public, instead of with Çengel. Each value carries the exact URL of its query, and the ideal gas is checked with nitrogen.

**Fixed**
- If matplotlib is missing when exporting a plot, the message gives a command that works on any computer: `pipx install --force sextant-eng`.
- On Windows, saving the output to a file or sending it to another program (`sextant thermo ... > output.txt`) no longer fails with symbols such as γ, ρ or ∠: the output is always UTF-8.

## [0.17.0] - 2026-12-24

### Añadido
- **Gas ideal con cp variable**: `gas_ideal('aire', T=300, P=1)` da T, P, h, s, v, u, cp, cv, γ, R, ρ y c a partir de dos datos. Funciona en la Hoja, en las ecuaciones de `Ctrl+R`, en el menú `Ctrl+F` y en `sextant calc`.
- Aviso cuando el fluido real es líquido y el modelo de gas ideal no vale, por ejemplo con agua a 20 °C y 10 bar.
- `diagrama(...)` admite estados de gas ideal. La campana y las isolíneas siguen siendo las del fluido real, y el título lo avisa.
- Hoja de ejemplo `brayton.sx`: ciclo Brayton de aire con rendimientos isentrópicos.

### In English

**Added**
- **Ideal gas with variable cp**: `ideal_gas('air', T=300, P=1)` gives T, P, h, s, v, u, cp, cv, γ, R, ρ and c from two data. It works in the Sheet, in `Ctrl+R` equations, in the `Ctrl+F` menu and in `sextant calc`.
- A warning when the real fluid is liquid and the ideal-gas model does not apply, for example with water at 20 °C and 10 bar.
- `diagram(...)` accepts ideal-gas states. The dome and the isolines are still those of the real fluid, and the title says so.
- Example sheet `brayton.sx`: air Brayton cycle with isentropic efficiencies.

## [0.16.0] - 2026-12-24

### Añadido
- **56 plásticos comunes** (PE, PP, PVC, PS, ABS, PC, PMMA, POM, PTFE, nailon, epoxi…) del MIL-HDBK-700A (1975), con y sin fibra de vidrio: `material('PP')`, `material('PEAD')`, `material('nailon 6')`. El manual da rangos: el valor es el punto medio y la ficha enseña también el rango. Sirven para comparar y preseleccionar, no para calcular.

### Cambiado
- Los rankings, los filtros y los diagramas de Ashby incluyen ahora estos plásticos. Para quitar todos los polímeros: `family!='Polímero'`.

### In English

**Added**
- **56 common plastics** (PE, PP, PVC, PS, ABS, PC, PMMA, POM, PTFE, nylon, epoxy…) from MIL-HDBK-700A (1975), with and without glass fiber: `material('PP')`, `material('HDPE')`, `material('nylon 6')`. The handbook gives ranges: the value is the midpoint and the data sheet also shows the range. They are for comparing and shortlisting, not for calculating.

**Changed**
- Rankings, filters and Ashby diagrams now include these plastics. To leave out all polymers: `family!='Polymer'`.

## [0.15.0] - 2026-12-23

### Cambiado
- **La interfaz ya no tiene pestañas.** Sextant abre la Hoja, y `Ctrl+P` abre las herramientas: Termodinámica, Psicrometría, Materiales, Tabla periódica e Ingeniería naval. Todas ocupan la pantalla entera y con `Esc` se vuelve a la Hoja.
- Al volver a una herramienta, sigue como se dejó: los datos escritos y el historial. Antes, Materiales, la tabla periódica e Ingeniería naval empezaban de cero.
- Las teclas `1`, `2` y `3` ya no cambian de pestaña. `sextant thermo` y `sextant psychro` siguen abriendo su pantalla.

### Arreglado
- En la Hoja, el panel de detalle de un diagrama ya no enseña comas sueltas por las curvas sin nombre. Si ninguna lo tiene, sale el título del diagrama.

### In English

**Changed**
- **The interface no longer has tabs.** Sextant opens the Sheet, and `Ctrl+P` opens the tools: Thermodynamics, Psychrometrics, Materials, Periodic table and Naval engineering. Each one takes the whole screen, and `Esc` goes back to the Sheet.
- When you go back to a tool, it is as you left it: the data you typed and the history. Before, Materials, the periodic table and Naval engineering started from scratch.
- The `1`, `2` and `3` keys no longer switch tabs. `sextant thermo` and `sextant psychro` still open their screen.

**Fixed**
- In the Sheet, the detail panel of a diagram no longer shows stray commas for unnamed curves. If none has a name, it shows the title of the diagram.

## [0.14.0] - 2026-12-23

### Añadido
- **194 maderas** del *Wood Handbook* (USDA, 2010), secas y en verde, en la dirección de la fibra y en la perpendicular, con nombre en español en las más conocidas: `material('White oak')`, `material('roble blanco americano')`.
- **14 polímeros de altas prestaciones** (PEEK, PEI, PPS, PSU, poliimidas…) de un informe de la NASA. Sin densidad, porque el informe no la da.

### Cambiado
- Los rankings por peso (`E^0.5/rho`, `Su/rho`…) incluyen ahora las maderas. Para quitarlas: `family!='Madera'`.
- En los diagramas de Ashby cada familia tiene siempre su símbolo y la recta del índice ya no tapa los puntos.

### Arreglado
- En inglés, los rankings y los filtros de compuestos mezclaban los ensayos con humedad con los secos y daban valores distintos que en español (fallo de la 0.13.0).

### In English

**Added**
- **194 woods** from the *Wood Handbook* (USDA, 2010), dry and green, parallel and perpendicular to the grain: `material('White oak')`.
- **14 high-performance polymers** (PEEK, PEI, PPS, PSU, polyimides…) from a NASA report. Without density, because the report does not give it.

**Changed**
- Rankings by weight (`E^0.5/rho`, `Su/rho`…) now include woods. To leave them out: `family!='Wood'`.
- In Ashby diagrams each family always has its own symbol, and the index line no longer covers the points.

**Fixed**
- In English, rankings and filters of composites mixed wet and dry tests and gave different values than in Spanish (bug in 0.13.0).

## [0.13.0] - 2026-12-23

### Añadido
- **Sextant en español y en inglés**: la interfaz, la línea de comandos, los resultados, los errores, los elementos y los datos de materiales. Usa el español si el sistema está en español y el inglés en los demás casos. Se cambia con `Ctrl+P` → *Idioma*, con `--lang es` o `--lang en`, o con la variable `SEXTANT_LANG`.
- **Nombres de función en inglés**: `state` es lo mismo que `estado`, `sweep` que `barrido`, `RH` que `HR`… Los dos valen siempre, así que una hoja `.sx` funciona en cualquier idioma. Las hojas que usan `air` o `state` como variable siguen funcionando.
- Los filtros y las búsquedas de materiales y elementos admiten los dos idiomas: `family=='Titanium'` o `family=='Titanio'`, `element('iron')` o `elemento('hierro')`.
- **Documentación en inglés** en <https://dacongan.github.io/sextant/en/>, con selector de idioma, y hojas de ejemplo en `examples/en/`.
- `sextant thermo --list` es lo mismo que `--lista`.

### Cambiado
- Si tu sistema no está en español, Sextant se abre ahora en inglés. Para dejarlo en español, `Ctrl+P` → *Idioma*.

### Arreglado
- El texto de ayuda de la Hoja vacía ya enseña las unidades entre corchetes; antes `[bar]` no se veía.

### In English

**Added**
- **Sextant in English and Spanish**: the interface, the command line, results, errors, elements and materials data. It uses Spanish if the system is in Spanish and English otherwise. Change it with `Ctrl+P` → *Language*, with `--lang en` or `--lang es`, or with the `SEXTANT_LANG` variable.
- **English function names**: `state` is the same as `estado`, `sweep` as `barrido`, `RH` as `HR`… Both always work, so an `.sx` sheet works in any language. Sheets that use `air` or `state` as a variable still work.
- Filters and searches of materials and elements accept both languages: `family=='Titanium'` or `family=='Titanio'`, `element('iron')` or `elemento('hierro')`.
- **Documentation in English** at <https://dacongan.github.io/sextant/en/>, with a language selector, and example sheets in `examples/en/`.
- `sextant thermo --list` is the same as `--lista`.

**Changed**
- If your system is not in Spanish, Sextant now opens in English. To keep it in Spanish, `Ctrl+P` → *Language*.

**Fixed**
- The help text of the empty Sheet now shows the units in brackets; before, `[bar]` was not visible.

## [0.12.0] - 2026-12-23

### Añadido
- **Compuestos**: 39 materiales del MIL-HDBK-17-2F, casi todos de fibra de carbono, en la dirección de la fibra o la transversal, a varias temperaturas y con humedad: `material('AS4/3501-6', direction=2)`, `material('T650-35/976', temp=121 [C], wet=True)`. Entran en los rankings y en los diagramas de Ashby, con un aviso.
- **Catálogo de materiales**: `sextant materials`, o «Materiales» en `Ctrl+P`, con buscador, lista por familias, ficha con su fuente, diagrama de Ashby y curva de tensión-deformación. `Enter` envía el material a la Hoja.
- **Curva de tensión-deformación** aproximada: `tension_deformacion('7075-T651')` o `sextant materials 7075-T651 --curve`. En los metales se calcula con Ramberg-Osgood; no es un ensayo.
- **Cerámicas**: 52 materiales de informes del NIST y de la NASA (óxidos, carburos, nitruros…), con su tenacidad a la fractura `KIC`: `material('nitruro de silicio AS800')`.
- **Filtros de materiales**: `Ctrl+F` en el catálogo abre un panel con la tracción que debe aguantar y su coeficiente de seguridad, el agua en la que trabaja, la familia y el mínimo y el máximo de cada propiedad. Dice cuántos cumplen y a cuántos les falta algún dato.
- **Corrosión**: `sea` (agua de mar), `scc` (agrietamiento en agua salada) y `fresh` (agua dulce) en la ficha y en los filtros, cada una con su fuente.
- **Buscador en el menú de funciones**: con `Ctrl+F` abierto, basta con empezar a escribir. Las casillas de los formularios enseñan un ejemplo.
- `sextant materials` admite `--direction`, `--temp`, `--wet`, `--basis` y `--curve`.
- `sextant calc` admite unidades entre corchetes, como la Hoja: `sextant calc "3 [m] * 2 [kN]"`.
- `buscar_material` y `ranking` admiten también una familia: `buscar_material('titanio', where='Sy>900')`.

### Arreglado
- `sqrt` funciona con unidades: `v = sqrt(2*9.81 [m/s^2]*h)` da m/s. Antes daba un error.
- `tabla` admite unidades en el paso: `tabla('Water', 'satT', 10 [C], 50 [C], 10 [K])`.
- Los errores más habituales (unidades que no cuadran, tamaños de matrices, datos que faltan, coma decimal…) se explican en español y, si se puede, con la solución.
- Un entero enorme (`2^100000`) ya no da error al mostrarse: sale en notación científica.
- La ecuación de un ajuste ya no lleva términos que son solo redondeo (`- 1.2e-15*x`).

### Cambiado
- La paleta de comandos (`Ctrl+P`) empieza por las pestañas y las pantallas; los ajustes van al final.
- El catálogo de sustancias enseña y reconoce el nombre español de 27 fluidos más.
- `sextant materials` sin nada detrás abre el catálogo; antes escribía la lista entera.
- **Teclas para Mac**: ninguna acción depende ya de las teclas de función ni de `RePág`/`AvPág`. `Ctrl+T` cambia entre el diagrama y la tabla (antes, `F3`), `Ctrl+L` abre el catálogo de sustancias (antes, `F4`) y `Ctrl+N` enseña más datos en la tabla periódica. Las teclas antiguas siguen valiendo.

## [0.11.0] - 2026-12-23

### Añadido
- **Materiales**: `sextant materials` (alias `materiales`) y, en la Hoja, `material`, `buscar_material`, `ranking`, `indices` y `referencia`. Propiedades de unas cien aleaciones del MIL-HDBK-5J, con filtros, índices de Ashby y la referencia de cada dato, también en BibTeX. Admite materiales propios en CSV.
- **Diagramas de Ashby**: `ashby('E-rho', 'E^0.5/rho')` o `sextant materials --diagram E-rho`, por familias y con la recta del índice, en la terminal o en PDF, SVG o PNG.
- **Tabla periódica**: `sextant elements` (alias `elementos`), normal o ampliada, con las propiedades de los 118 elementos. En la Hoja, `elemento('Fe')`.
- **Orbitales**: con `Tab` en la tabla periódica, los orbitales de cada elemento en 3D, calculados con la función de onda, y sus electrones por subcapa.

## [0.10.0] - 2026-12-23

### Añadido
- `sextant naval` (o «Ingeniería naval» en `Ctrl+P`): pantalla de ingeniería naval con el casco en 3D, sombreado, a escala y con sus líneas de formas, dibujado desde la cartilla de semimangas. Se gira con las flechas o el ratón, marca K, B, G, M y F, y se escora, se corta por crujía y se cambia el KG con el teclado. Tiene también el plano de formas (longitudinales, líneas de agua y caja de cuadernas, numeradas desde popa), la sección con el brazo GZ y la curva de áreas, y envía el cálculo a la Hoja.
- `estabilidad(H, kg=4.6 [m], heel=5)`: GM, brazo GZ y momento adrizante con las hidrostáticas `H`.
- Tablas paramétricas en la Hoja: `barrido(P1, 1 [bar], 9 [bar], eta)` resuelve la hoja para varios valores de un dato con `Ctrl+R`; `Ctrl+G` dibuja la tabla y `file=` la guarda en CSV, PDF, SVG o PNG. Ejemplo en `examples/rankine_presion.sx`.
- Tamaño y resolución al exportar gráficas: `file='g.pdf 12x6'` (cm), `file='g.pdf 1x1'` (proporción) o `file='g.png 12x6 600dpi'`, en cualquier `file=` y en `--file`. En el visor (`Ctrl+G` y `e`) se eligen en dos desplegables, y al guardar sale la línea `\includegraphics` para LaTeX.
- `convert('kJ/kg', 'Btu/lb')`: factor de conversión para multiplicar, como en EES, y `converttemp('C', 'F', 25)` para temperaturas. Están en la Hoja, en `sextant calc` y en el menú `Ctrl+F` (categoría Unidades).
- `sextant units "250 MPa" ksi` (alias `unidades`) cambia de unidad desde la terminal.
- Unidades de ingeniería: `CV`, `PS`, `TR`, `frig/h`, `tep`, `MMBtu`, `cfm`, `gpm`, `lpm`, `mca`, `mmca`, `kp/cm2`, `psia`, `bara`, `lbm`, `lbmol`, `Nm`, `nudos`, `RPM`, `galUK`, `ppb`, `clo`, `met`… La lista está en la página «Unidades» de la documentación.
- Los exponentes se pueden escribir pegados (`m3/h`, `N/mm2`) y el guion multiplica como en EES (`kJ/kg-K`).
- Matrices con unidad en la Hoja, una para toda la matriz: `F = [10; 20] [kN]` o `F [kN] = [10; 20]`. Se pueden sumar, multiplicar (`K*u`, `K**-1*F`), cambiar de unidad (`F [N]`) y leer por elementos (`F[0]`). Detrás de una lista, la unidad se pone a cada elemento: `linear(A, b) [mm]`.
- `linear`, `gauss`, `inv`, `det` y `autovalores` tienen en cuenta la unidad de la matriz: con K en kN/m y F en kN, `linear(K, F)` da x en m.
- Las presiones manométricas (`barg`, `psig`) dan un error que explica que hay que escribir la absoluta.

### Cambiado
- Las gráficas exportadas tienen estilo de figura de revista (letra Times de 9 pt, colores que se distinguen en blanco y negro) y miden justo lo pedido: 12 × 8 cm si no se dice nada (antes, unos 16 × 12). Los PNG salen a 300 dpi (antes, 200).
- La interfaz se adapta al tamaño de la terminal, desde 60×20. En las estrechas, el menú `Ctrl+F` enseña las listas o el formulario; en Termo y Psicro, si no caben el diagrama y la tabla, `F3` cambia de uno a otro.
- Menú de funciones más claro: nombres y descripciones en columnas, casillas de una línea con el nombre de cada dato, qué se escribe y su valor por defecto, y la vista previa siempre a la vista.
- La paleta de comandos (`Ctrl+P`) está en español.

### Incompatible
Si tienes hojas de la v0.9.0 o anteriores, busca en ellas `[%]`, `[deg]` y las unidades de la tabla: algunas líneas dan ahora otro número sin ningún aviso.

- Estas unidades significaban otra cosa y ahora son las de ingeniería:

  | Unidad | Antes | Ahora |
  |---|---|---|
  | `[cfm]` | centifermi | pie cúbico por minuto |
  | `[mca]` | microaño | metro de columna de agua |
  | `[PS]` | petasiemens | caballo de vapor |
  | `[TR]` | 10¹² veces la constante de los gases | tonelada de refrigeración |
  | `[R]` | constante de los gases | grado Rankine |
  | `[fg]` | femtogramo | frigoría |
  | `[bbl]` | barril de 119 L | barril de petróleo, de 159 L |

- `[kJ/kg/K]` es ahora kJ/(kg·K); antes, la segunda barra multiplicaba. `[W/mK]` es W/(m·K), no vatios por milikelvin.
- Una cuenta sin unidad con `[%]` (o `[ppm]`) se pasa ahora a esa unidad: `sqrt(0.0625) [%]` da 25 % y `e4.x [%]`, 88.7 %. Antes se le pegaba el símbolo sin convertir (0.25 %). Un número escrito no cambia: `50 [%]` es 50 %. **Si en una hoja habías puesto `x*100 [%]` para compensarlo, quita el `*100`**: `0.25*100 [%]` daba 25 % y ahora da 2500 %.
- `asin`, `acos`, `atan` y `atan2` con `[deg]` detrás se pasan a grados: `atan(1) [deg]` da 45° (antes, 0.785°). Si lo habías compensado con `atan(1)*180/pi [deg]`, sigue dando 45° y no hay que cambiar nada.
- `nombre [unidad] = valor` significa ahora lo mismo que `nombre = valor [unidad]`. Cambian tres casos: `phi [deg] = pi/6` da 0.52° al escribir (antes, 30°; para eso, `pi/6 [rad]`), `eta [%] = 0.3` es 0.3 % (antes, 30 %) y `P [bar] = 3` cambia el valor de una `P` que ya existía (antes, un error).

### Corregido
- La app podía cerrarse con un error al arrancar si dos partes cargaban CoolProp en el mismo instante.
- En la Hoja, `phi [deg] = 30` daba 1718.87° al escribir; `P [bar] = 10` y `T [C] = 25`, un error de unidades; y `eta [%] = 30`, 3000 %. Ahora dan 30°, 10 bar, 25 °C y 30 %, igual que con `Ctrl+R`.
- Al abrir la app, un cálculo podía fallar a veces con «Cannot operate with Quantity and Quantity of different registries». Ya no pasa.
- En psicrometría, la humedad relativa, la eficiencia y el bypass admiten `[%]`: `aire(T=25, HR=50 [%])` daba un error y `humidificar(..., HR=80 [%])`, un resultado equivocado sin avisar.
- En la Hoja, un resultado largo ocupaba varias líneas en terminales estrechas y descolocaba los de debajo. Ahora se corta con «…».
- En la Hoja, `atan(1) [deg]` daba 0.7854° en lugar de 45°. Ahora `asin`, `acos`, `atan` y `atan2` con `[deg]` detrás se pasan a grados, también al resolver sistemas (`phi [deg] = atan(Q/P)`).
- Una matriz multiplicada por algo con unidad (`A*5 [kN]`) cerraba la app y `sextant solve`. Ahora se muestra con su unidad.
- `K.inv()`, `K.det()`, `K.pinv()`, `K.adjugate()`, `K.norm()`, `K.row(0)`, `K.col(0)` y `K.H` perdían la unidad de la matriz sin avisar: con K en kN/m y F en kN, `K.inv()*F` salía en kN y no en m. Ahora la conservan, igual que `inv(K)` y `det(K)`.
- `rect` admite el ángulo con unidad: `rect(230 [V], 30 [deg])` daba 230 ∠ 0.52° sin avisar, y ahora 230 ∠ 30°. También vale `[rad]`; con cualquier otra unidad da un error.
- Con `Ctrl+R`, `a = 30` y `phi [deg] = a` daban bien los 30°, pero avisaban de un residuo falso de 0.98. Con otras unidades (`P [bar] = a`, `T [C] = a`) la línea se quedaba sin comprobar. Ahora se comprueban todas.

## [0.9.0] - 2026-12-22

### Añadido
- Pruebas automáticas en Linux, macOS y Windows con Python 3.11 y 3.14 (GitHub Actions).
- `pol`, `rect`, `power` y `roots` aceptan valores con unidad. Por ejemplo, `rect(230 [V], 30)` da el fasor en V, `pol(Z)` da el módulo en Ω y `power(U, I)` da S en VA.
- Los nombres de variables se muestran como en EES: `eta` como η, `Delta_T_1` como ΔT₁, `m_dot` como ṁ y `P_1` como P₁. Los subíndices con letras van a tamaño normal y en tenue (`W_neto` se ve como W y «neto» apagado). La columna de resultados de la Hoja muestra «nombre = valor».
- Hojas de ejemplo en `examples/`: ciclo Rankine, climatización, circuito con fasores e hidrostática de una gabarra.
- README en inglés (`README.md`) y en español (`README.es.md`), y la web de documentación en <https://dacongan.github.io/sextant/>.
- Plantillas para avisar de fallos y pedir funciones en GitHub.
- Los fluidos se agrupan como en un catálogo: agua, aire y gases, refrigerantes naturales, HFO y HCFO, HFC y PFC, CFC y HCFC, mezclas, hidrocarburos, siloxanos y otros. Lo muestra `sextant thermo --lista`.
- Más nombres de fluidos en español, con o sin tildes: neón, xenón, monóxido de carbono, benceno, etanol…
- Diagramas sin datos. Las pestañas Termo y Psicro dibujan desde el principio la campana del fluido de la casilla y la carta psicrométrica a 1 atm (o a la altitud o presión que se escriba), y la tecla `e` las exporta. En la Hoja: `diagrama('p-h', fluid='R134a')`, `diagrama('psicro')` o `diagrama(altitude=1500)`.
- Catálogo de sustancias en la pestaña Termo y en el formulario de estado del menú de funciones: botón «Catálogo» o `F4`, con los fluidos por grupos y un buscador por nombre, nombre en español o número R.

### Corregido
- Cambiar entre diagramas p-h y P-v en Termo, o cambiar el tamaño de la ventana con uno abierto, ya no cierra la app con «expected a positive input». El logaritmo de los ejes lo aplica ahora Sextant una sola vez, porque plotext lo repetía en cada redibujo.
- Los ejes de los diagramas y de las gráficas en la terminal llevan marcas redondas (0, 100, 200…; en escala log, 0.01, 0.1, 1, 10…) y una flecha que indica qué nombre es de cada eje.
- Rutas de Windows entre comillas (`file='C:\Users\yo\g.pdf'`) en la Hoja y en `sextant calc`.
- Una hoja `.sx` que no está en UTF-8 ya no cierra la app al abrirla: se avisa y no se sobrescribe.
- Resolver con `Ctrl+R` una hoja que tiene una matriz (`Y = [1 2; 3 4]`) ya no da «Sintaxis no válida».
- La fase de un estado por encima de la temperatura crítica y por debajo de la presión crítica (agua a 30 bar y 400 °C) sale como «vapor sobrecalentado», no «gas supercrítico», y la de uno por encima de la presión crítica y por debajo de la temperatura crítica, como «líquido comprimido». «Fluido supercrítico» queda para cuando las dos superan las críticas.
- En la Hoja, las comillas dobles dentro de los paréntesis de una llamada son texto, no un comentario: `edo("y'' + 4*y = 0", "y(0)=1, y'(0)=0")` ya funciona. Fuera de los paréntesis siguen siendo un comentario.
- En la pestaña Termo, elegir un estado del historial justo después de cambiar el fluido ya no hace que el diagrama vuelva al fluido de la casilla.

## [0.8.0] - 2026-12-19

### Cambiado
- La interfaz se queda con tres pestañas: Hoja, Termo y Psicro, más el visor de gráficas. Complejos, sistemas, cálculo, EDOs, estadística y naval se usan desde la Hoja.

### Añadido
- Menú de funciones con `Ctrl+F` en la Hoja, por categorías. Tiene formularios, vista previa en vivo y Enter para insertar la línea en la Hoja.
- Autocompletado de funciones con `Tab`, con la firma como pista.
- Los archivos `.sx` llevan en la cabecera la versión del formato. Sextant avisa si la hoja es de una versión más nueva.

## [0.7.1] - 2026-12-19

### Añadido
- Unidades eléctricas: `[VA]`, `[VAr]`, `[Ω]`, `[S]`, `[H]`… Los resultados se simplifican (`V/Ω` → A, potencia en VA).
- `conj`, `re` e `im`.

### Cambiado
- `[F]` es faradio. Fahrenheit se escribe `[ºF]` o `[°F]`.

## [0.7.0] - 2026-12-17

### Añadido
- Sistemas de ecuaciones en la Hoja, como en EES. `Ctrl+R` (o `F2`) resuelve ecuaciones escritas en cualquier orden. Las separa en bloques, comprueba las unidades y muestra los residuos.
- Valores iniciales (`T2 ~ 300 [C]`) y límites (`0 <= x <= 1`), incógnitas complejas y propiedades de termo dentro de las ecuaciones (`estado('Water', P=P2, s=s1).h`).
- `sextant solve hoja.sx` resuelve un archivo desde la terminal.

## [0.6.0] - 2026-12-16

### Añadido
- Arquitectura naval con datos tabulados: flotación, volumen de carena por cuadernas o por flotaciones e hidrostáticas completas desde la cartilla de semimangas (KB, BM, KM, TPC), con Simpson 1/3, Simpson 3/8 o trapecios.

## [0.5.0] - 2026-12-16

### Añadido
- Matrices con sintaxis de MATLAB (`[2 1 -1; -3 -1 2]`), Gauss-Jordan paso a paso con fracciones exactas, `det`, `inv`, `rank` y autovalores.
- Estadística: normal, t de Student, χ² y F, intervalos de confianza y contrastes.
- Ajustes por mínimos cuadrados: lineal (± incertidumbre y r²), polinómico, exponencial, potencial y `curve_fit` genérico, con datos pegados o leídos de un CSV.

## [0.4.3] - 2026-12-16

### Añadido
- Diagramas de Termo y Psicro exportables a PDF, SVG o PNG para LaTeX, desde la Hoja (`diagrama(...)`), las pestañas y la terminal.
- Ecuaciones de una incógnita en la Hoja: despeja la que falta.
- Temas de color de Textual, con `sextant --theme`.

## [0.4.2] - 2026-12-16

### Añadido
- La Hoja: cálculo por líneas con variables encadenadas, unidades entre corchetes (`P1 = 10 [bar]`), comentarios y archivos `.sx`.
- Sistemas de EDOs con Euler explícito, implícito y RK4 (v0.4.1, sin etiqueta propia).

### Eliminado
- La pestaña Calc. La sustituye la Hoja.

## 0.4.0 - 2026-12-16

### Añadido
- Cálculo: primitivas, integrales definidas e impropias, derivadas y límites. Trapecios, Simpson 1/3 y Simpson 3/8 con su tabla.
- EDOs: `dsolve`, y Euler explícito e implícito, Heun, punto medio y RK4 con su tabla de pasos y la comparación con `solve_ivp`.
- Gráficas 2D y 3D en la terminal (`plot`), exportables a PDF, SVG o PNG.

## [0.3.0] - 2026-12-16

### Añadido
- Psicrometría: estados del aire húmedo, procesos con caudal y diagrama psicrométrico, en la pestaña Psicro y con `sextant psychro`.

## [0.2.0] - 2026-12-16

### Añadido
- Termodinámica con CoolProp: la pestaña Termo con los diagramas T-s, p-h, P-v y h-s, `sextant thermo` y tablas tipo Çengel (`sextant table`).

## [0.1.0] - 2026-12-16

### Añadido
- Primera versión: `sextant calc`, el evaluador con funciones permitidas, complejos y fasores, sistemas lineales y la interfaz con pestañas.

[Sin publicar]: https://github.com/Dacongan/sextant/compare/v1.5.0...HEAD
[1.5.0]: https://github.com/Dacongan/sextant/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/Dacongan/sextant/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/Dacongan/sextant/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/Dacongan/sextant/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/Dacongan/sextant/compare/v1.0.1...v1.1.0
[1.0.1]: https://github.com/Dacongan/sextant/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/Dacongan/sextant/compare/v0.17.0...v1.0.0
[0.17.0]: https://github.com/Dacongan/sextant/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/Dacongan/sextant/compare/v0.15.0...v0.16.0
[0.15.0]: https://github.com/Dacongan/sextant/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/Dacongan/sextant/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/Dacongan/sextant/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/Dacongan/sextant/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/Dacongan/sextant/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/Dacongan/sextant/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/Dacongan/sextant/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/Dacongan/sextant/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/Dacongan/sextant/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/Dacongan/sextant/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/Dacongan/sextant/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/Dacongan/sextant/compare/v0.4.3...v0.5.0
[0.4.3]: https://github.com/Dacongan/sextant/compare/v0.4.2...v0.4.3
[0.4.2]: https://github.com/Dacongan/sextant/compare/v0.3.0...v0.4.2
[0.3.0]: https://github.com/Dacongan/sextant/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Dacongan/sextant/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Dacongan/sextant/releases/tag/v0.1.0
