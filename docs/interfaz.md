# Recorrido por la interfaz

El tema por defecto, `sextant`, es neutro, para muchas horas: texto gris claro sobre un fondo casi negro, en ámbar lo activo y los títulos, y en rojo los errores. Todo se maneja con el teclado (el ratón también funciona).

Con `Ctrl+P` → *Tema* se elige otro. `sextant-verde` es el de las versiones anteriores, de terminal clásica: datos en verde fósforo sobre negro. El texto y los diagramas toman los colores del tema elegido, también los ANSI como `ansi-dark`, que usan los colores de tu terminal. El tema elegido se guarda en `~/.config/sextant/config.json` y se aplica la próxima vez. Para probar uno sin guardarlo: `sextant --theme ansi-dark`. En los dos temas de Sextant, todos los textos tienen un contraste de 4,5 a 1 o más con su fondo, el mínimo de las [WCAG](https://www.w3.org/TR/WCAG22/#contrast-minimum) (AA). El color nunca es la única pista: con varias curvas, cada una lleva su símbolo encima y en la leyenda. En `sextant`, además, los colores de las curvas se distinguen con daltonismo.

Las gráficas exportadas a PDF, SVG o PNG llevan siempre fondo blanco, sea cual sea el tema.

El idioma también se cambia desde `Ctrl+P` (ver [Idioma](index.md#idioma)), y las cifras con que se enseña una [incertidumbre](hoja.md#incertidumbres), 1 o 2, y la coma o el punto decimal de las [gráficas exportadas](graficas.md#tamaño-y-resolución-para-informes).

## La Hoja y las herramientas

Al abrir Sextant estás en la **Hoja**. Las demás pantallas son herramientas y se abren con `Ctrl+P`: elige una con las flechas, o escribe el principio de su nombre, y pulsa `Enter`.

| Herramienta | Para qué | Desde la terminal |
|---|---|---|
| [Termodinámica](#termodinámica) | estados y saturación de un fluido, con su diagrama | `sextant thermo` |
| [Psicrometría](#psicrometría) | aire húmedo: estados, procesos y diagrama psicrométrico | `sextant psychro` |
| [Materiales](materiales.md) | catálogo con ficha, filtros y diagramas de Ashby | `sextant materials` |
| [Tabla periódica](materiales.md#tabla-periódica) | los 118 elementos y sus orbitales | `sextant elements` |
| [Ingeniería naval](#ingeniería-naval) | casco en 3D, hidrostáticas y estabilidad | `sextant naval` |
| [Circuitos](circuitos.md) | dibujar un circuito, resolverlo y llevarlo a LaTeX (desde la v1.2.0) | `sextant circuits` |
| [Estructuras](estructuras.md) | dibujar una viga, un pórtico o un arco y llevarlo a LaTeX (desde la v1.5.0) | `sextant structures` |

Cada una ocupa toda la pantalla. `Esc` vuelve a la Hoja, y si abres otra vez la herramienta, sigue como la dejaste hasta que cierres Sextant. Todas pueden enviar a la Hoja lo que has calculado o elegido.

## Hoja

<img src="capturas/hoja.svg" alt="La Hoja: a la izquierda las líneas de una turbina de vapor (con una ecuación despejada) y de un circuito de alterna, a la derecha el resultado de cada línea y abajo la tabla completa del estado de la línea del cursor" width="100%">

Es un editor de varias líneas, como en EES: cada línea se calcula sola y su resultado sale a la derecha, a su altura. Se recalcula cuando dejas de escribir, y si cambias una variable se actualizan las líneas que dependen de ella. Debajo aparece el resultado completo de la línea donde está el cursor (una tabla de vapor, los pasos de RK4…). Las hojas se guardan en archivos `.sx`. Son texto plano en UTF-8, y la primera línea (`// sx-format: 1 · Sextant 1.2.0`) indica la versión del formato (2 si la hoja tiene [incertidumbres](hoja.md#incertidumbres)); el editor no la muestra. Si abres una hoja guardada con un Sextant más nuevo, la app te avisa. Los `.sx` sin esa línea, de versiones anteriores, se abren igual.

<img src="capturas/sistemas.svg" alt="La Hoja resuelta con Ctrl+R: una turbina escrita en desorden en la que la presión de salida se itera dentro de estado(), y dos corrientes de malla complejas; a la derecha el valor de cada línea y abajo la tabla de la solución, los bloques y los residuos" width="100%">

Con `Ctrl+R`, la Hoja se resuelve entera como un sistema de ecuaciones, en cualquier orden, como en EES. Debajo salen la tabla de la solución, los bloques en el orden en que se han resuelto y el residuo máximo. Ver [Sistemas de ecuaciones](hoja.md#sistemas-de-ecuaciones-ctrlr).

<img src="capturas/menu.svg" alt="Menú de funciones abierto con Ctrl+F sobre la Hoja: a la izquierda las categorías, en el centro las funciones de Termodinámica y a la derecha el formulario de estado, con la sustancia, la propiedad que se calcula, dos datos con su unidad y la vista previa de la entalpía" width="100%">

Con `Ctrl+F` se abre el **menú de funciones**, para no tener que recordar nombres ni argumentos. Las funciones van por categorías (Termodinámica, Psicrometría, Complejos, Trifásica, Sistemas, Cálculo, EDOs, Laplace, Estadística, Naval, Secciones, Vigas, Tensiones, Pandeo, Materiales, Química, Gráficas y Unidades), cada una con su descripción. Al elegir una sale su formulario, con una casilla por argumento, y debajo la **vista previa** del resultado, calculada como en la Hoja y con sus variables. `Enter` escribe en la Hoja, debajo del cursor, una línea normal que se puede editar y guardar, como `r1 = pol(Z)`. Termodinámica y Psicrometría tienen un formulario propio: sustancia (con el catálogo, `Ctrl+L`), propiedad que se calcula, dos datos con su unidad y referencia, que da por ejemplo `h1 = estado('Water', P=10 [bar], T=300 [C]).h`.

Si ya sabes cómo empieza el nombre, `Tab` lo completa en la Hoja y enseña abajo sus argumentos: `ajuste_l` + `Tab` → `ajuste_lineal(`.

### Cambios sin guardar

Un punto (●) junto al nombre del archivo, abajo, indica que hay cambios sin guardar. Si sales (`Ctrl+Q`, o *Salir* en `Ctrl+P`) o abres otra hoja, Sextant pregunta si quieres guardarlos, seguir sin guardar o cancelar. Al guardar con el nombre de un archivo que ya existe, pregunta antes de sobrescribirlo.

Además, mientras haya cambios sin guardar, Sextant mantiene una **copia de recuperación**. Se actualiza 2 segundos después de dejar de escribir y, si escribes sin parar, como mucho cada 15. Si Sextant se cierra de golpe (se va la luz, se cierra la ventana de la terminal…), la próxima vez te ofrece la hoja:

- **Recuperar** la abre como estaba, con sus cambios sin guardar. El archivo original no cambia hasta que pulses `Ctrl+S`; si ha cambiado después de la copia, el diálogo te avisa.
- **Descartar** borra la copia.
- **Ahora no** (o `Esc`) la conserva para la próxima vez.

`sextant b.sx` ofrece solo la copia de `b.sx`. Las de otras hojas, y las de hojas sin nombre, salen al abrir `sextant` sin archivo. Puedes tener varias ventanas abiertas: cada una lleva su copia, y no se ofrecen las hojas que siguen abiertas en otra.

Las copias están en `~/.config/sextant/recovery/` y se borran solas al guardar o descartar. Si no se pueden escribir, la línea de abajo lo avisa y puedes seguir trabajando.

## Termodinámica

<img src="capturas/termo-r134a.svg" alt="Termodinámica con R134a saturado a −10 °C en el diagrama p-h: campana, isoterma, líquido y vapor saturados en ámbar y la tabla con columnas f, g y fg" width="100%">

La pantalla tiene tres zonas:

- **Izquierda:** el fluido, con autocompletado y el botón **Catálogo** (o `Ctrl+L`), la referencia de entalpía y dos propiedades. Si das una sola, sale la saturación. Debajo está el historial numerado.
- **Centro:** el diagrama **T-s**, **p-h**, **P-v** o **h-s**, con el nombre y la unidad de cada eje y marcas redondas (en p-h y P-v, potencias de 10). Sin datos ya sale la campana de saturación del fluido de la casilla, y cambia al elegir otro. Con un estado de ese fluido, dibuja además su isobara o isoterma, el estado activo en ámbar y los anteriores con su número.
- **Derecha:** todas las propiedades. En saturación, en columnas f, g y fg, como en las tablas de vapor.

Pulsando **Enter sobre la tabla**, el estado pasa a la Hoja como una línea que lo reproduce: `e1 = estado('Water', P=10 [bar], T=300 [C])  "Termo"`. Así queda escrito y se guarda con la hoja; luego usas `e1.h`, `e1.s`… Si `e1` ya existe, coge el siguiente nombre libre.

La tecla **`e`** abre el diagrama que se está viendo en el visor, con los estados del historial del mismo fluido (o la campana sola, si no hay ninguno), y propone guardarlo como `ts.pdf`, `ph.pdf`… (ver [Diagramas para LaTeX](graficas.md#diagramas-para-latex)).

## Psicrometría

<img src="capturas/psicro.svg" alt="Psicrometría: diagrama psicrométrico con curvas de humedad relativa y entalpía, cuatro estados unidos por procesos y el balance del último proceso" width="100%">

Es el diagrama psicrométrico (T frente a W), con las curvas de humedad relativa y, si las activas, las líneas de h, T húmeda y v constantes. Sale desde el principio, a 1 atm; para verlo a otra presión sin calcular ningún estado, escribe `altitud=1500` o `P=80 kPa` y pulsa Enter con los datos vacíos. Cada estado nuevo se une al anterior, de modo que se ve el proceso, por ejemplo enfriar, condensar, mezclar o recalentar. A la derecha aparece el balance de ese proceso por kg de aire seco: q sensible, latente y total, ΔW y SHF. **Enter sobre la tabla** manda el estado a la Hoja: `a1 = aire(T=25, HR=50)  "Psicro"`. La tecla **`e`** abre la carta en el visor, con los estados a la misma presión unidos en orden, y propone guardarla como `carta.pdf`.

## Ingeniería naval

`sextant naval`, o «Ingeniería naval» en `Ctrl+P`, abre una pantalla aparte con el casco en 3D, sombreado y con sus líneas de formas: obra viva en rojo, obra muerta en gris y el plano del mar translúcido. El casco sale de la cartilla de semimangas de la izquierda, con una fila por cuaderna y una columna por flotación, o del nombre de una matriz de la Hoja. A la derecha están las hidrostáticas y la estabilidad. Todo se recalcula al escribir. Empieza con un casco de ejemplo inventado.

La cartilla puede llegar hasta la cubierta. El calado T dice hasta qué flotación se calcula, y tiene que ser una de las de la cartilla.

Se marcan K (quilla), B (centro de carena), G (centro de gravedad), M (metacentro) y F (centro de flotación). Con escora sale también el brazo GZ, y GM pasa a rojo si el barco es inestable.

| Tecla | Qué hace |
|---|---|
| flechas o arrastrar con el ratón | girar el casco (`Mayús` + flecha, de 2° en 2°) o desplazar los planos |
| `+` `-` o la rueda · `r` | zoom · volver a la vista inicial |
| `1`-`7` | casco en 3D, plano de formas, caja de cuadernas, líneas de agua, longitudinales, estabilidad (sección con el brazo GZ) y curva de áreas |
| `n` / `N` | resaltar la cuaderna siguiente / anterior en los planos, con sus datos |
| `f` | pantalla completa: quita los paneles de los lados |
| `g` / `G` | subir / bajar G 0.1 m |
| `a` / `d` | escorar 1° a babor / a estribor |
| `c` | corte por crujía: quita la banda de delante para ver el interior |
| `l` | solo las líneas de formas, sin relleno |
| `m` | mover el mar |
| `t` | tablas de multiplicadores, productos y sumas |
| `h` | escribir el cálculo en la Hoja |
| `Esc` | de una casilla al dibujo, y del dibujo a la Hoja |

- El **plano de formas** (`2`) sigue la disposición europea: proa a la derecha y cuadernas numeradas desde popa, que es la 0. Tiene las tres vistas: longitudinal (con las longitudinales L1, L2…), horizontal (líneas de agua, con su altura en metros) y transversal (caja de cuadernas, con popa a la izquierda y proa a la derecha). El título dice cuánto se acorta la eslora. Las líneas de agua (`4`) y las longitudinales (`5`), en grande, van partidas en popa (arriba) y proa (abajo) para que el casco casi no se deforme.
- El casco en 3D se dibuja a escala, con las formas suavizadas entre los puntos de la cartilla. Los cálculos usan solo los puntos.
- GZ = GM·sen φ solo vale para escoras pequeñas: por encima de 10° sale un aviso, y para eso está [`curva_gz`](naval.md#curva-gz-a-grandes-ángulos) en la Hoja. El barco se supone sin trimado.
- Con los temas ANSI el casco sale solo con líneas.

## Tamaño de la terminal

Sextant se adapta a la terminal y funciona desde unas 60 columnas y 20 filas; con 120×36 o más se ve todo a la vez.

- **Buscar una función**: con el menú abierto, empieza a escribir y salen las de todas las categorías.
- **Menú de funciones**: con menos de 116 columnas, la lista solo enseña los nombres (la descripción sale en el formulario). Con menos de 72, se ven las listas o el formulario: `Enter` pasa al formulario y `Esc` vuelve.
- **Termodinámica y Psicrometría**: con menos de 116 columnas, la tabla va debajo del diagrama. Si además hay menos de 36 filas, se ve uno de los dos: al calcular sale la tabla, y `Ctrl+T` cambia.

## Teclado

| Tecla | Acción |
|---|---|
| `Enter` | calcula (en la Hoja, nueva línea: se calcula sola) |
| `Tab` / `Shift+Tab` | pasa a la casilla siguiente o anterior |
| `Ctrl+S` (en la Hoja) | guarda la hoja en un `.sx` |
| `Ctrl+R` (en la Hoja) | ▶ Resolver: resuelve la hoja entera como sistema de ecuaciones |
| `Ctrl+O` (en la Hoja) | abre un `.sx`; si hay cambios sin guardar, pregunta antes |
| `Ctrl+G` (en la Hoja) | abre en el visor la gráfica de la línea del cursor, también la de una tabla paramétrica (`barrido`) |
| `Ctrl+L` (en la Hoja) | exporta la hoja a LaTeX, como fragmento o como documento completo |
| `Ctrl+F` (en la Hoja) | menú de funciones: elige una, rellena su formulario y `Enter` la escribe en la Hoja |
| `Tab` (en la Hoja, tras el principio de un nombre) | completa el nombre de la función y enseña sus argumentos |
| `Enter` sobre la tabla (Termodinámica, Psicrometría) | envía el estado a la Hoja |
| `e` (Termodinámica, Psicrometría) | abre el diagrama en el visor para exportarlo a PDF, SVG o PNG |
| `Ctrl+T` (Termodinámica, Psicrometría, en terminales pequeñas) | cambia entre el diagrama y la tabla |
| `Ctrl+L` (en la casilla de la sustancia de Termodinámica o del menú de funciones) | abre el catálogo de sustancias |
| `Ctrl+P` | herramientas y ajustes: escribe el nombre de una herramienta para abrirla, *Tema* para cambiar de tema, *Idioma* para cambiar de idioma o *Incertidumbre* para verla con 1 o 2 cifras |
| `Esc` (en una herramienta) | vuelve a la Hoja |
| `Ctrl+Q` | sale de la app; si hay cambios sin guardar, pregunta antes |

Ninguna acción necesita las teclas de función ni `RePág`/`AvPág`, que en un Mac van con `fn`. Si las tienes a mano, `F2` equivale a `Ctrl+R`, `F3` a `Ctrl+T` y `F4` a `Ctrl+L`. En un Mac, `Ctrl` es la tecla `control`, no `cmd`.
