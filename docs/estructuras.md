# Estructuras

*Disponible desde la v1.5.0.*

Un editor para dibujar vigas, pórticos y arcos con sus apoyos, sus cargas y sus cotas, con el ratón o el teclado, y llevarlos a LaTeX con el criterio de signos. Solo los dibuja: no calcula las reacciones ni los esfuerzos. Una viga recta se puede [enviar a la Hoja](#resolver-una-viga-recta), que la resuelve con [`viga`](resistencia.md#vigas). Se abre con `Ctrl+P` → *Estructuras* o desde la terminal:

```console
sextant structures            # el editor, vacío
sextant viga.sxe              # abre esa estructura; si no existe, se crea al guardar
```

<img src="capturas/estructuras.svg" alt="Editor de estructuras: un pórtico a dos aguas con una rótula, viento en un pilar, una carga en el faldón, un peso y sus cotas; a la derecha, la paleta de elementos y las propiedades de la carga elegida" width="100%">

Se maneja como el de [circuitos](circuitos.md#dibujar): paleta a la derecha, `/` para buscar, `Esc` para soltar, `Ctrl+Z` para deshacer, y el pie enseña las teclas que sirven en cada momento.

## Dibujar

1. **Las barras**: coge una en la paleta (o `v`) y arrastra de un extremo a otro. Para seguir, arrastra desde el extremo de una barra: de ahí sale otra.
2. **Apoyos, letras y rótulas**: un clic en la barra. Las letras van solas (A, B, C…), y el empotramiento se gira según su barra.
3. **Cargas**: la fuerza, el peso y el momento, con un clic; la repartida, arrastrando sobre la barra. Salen con un nombre (`P`, `q`), que se cambia en sus propiedades por `q = 4 [kN/m]`.
4. **Cotas**: `L` pone todas las que faltan.

El cursor se engancha a los extremos de cada barra, a su centro, a sus tercios y cada 0,5 cm, también si es inclinada o curva. Cualquier otro sitio se escribe en las propiedades.

| Tecla | Elemento | Tecla | Elemento |
|---|---|---|---|
| `v` | barra | `q` | carga repartida |
| `t` | tirante | `P` | fuerza |
| `c` · `C` | arco circular · parabólico | `W` | peso |
| `n` | letra de un nudo | `M` | momento |
| `r` | rótula | `l` | cota |
| `1` · `2` · `3` | apoyo fijo · móvil · empotramiento | `L` | todas las cotas que faltan |

El ángulo y la línea de guía se cogen en la paleta.

Puedes dibujar en cualquier orden. Si algo está sin acabar, como un apoyo que no toca ninguna barra, abajo dice qué es; hasta que se arregle no se puede exportar, pero sí guardar.

## Cambiar lo dibujado

Elige un elemento con un clic o con `Tab`. Sin nada elegido, las propiedades son las del dibujo: su [escala](#la-escala), la notación y la leyenda.

| Con el ratón | Tecla | Qué hace |
|---|---|---|
| doble clic | `Enter` | ir a las propiedades |
| arrastrar | `m` | mover; una barra se lleva lo que tiene encima |
| arrastrar un extremo de la elegida | `e` | alargar. Si es una barra, se mueve el nudo entero |
| | `g` · `G` · `a` | girar 90°, al revés o a un ángulo exacto |
| | `y` | reflejar de izquierda a derecha |
| | `x` | invertir: el sentido de una fuerza, de un momento o de una barra, o hacia dónde crece una carga |
| | `o` | pasar al otro lado una carga, una cota, una fuerza o la curva de un arco |
| | `w` | dirección de una carga (perpendicular, vertical o en planta) o de una cota (paralela, horizontal o vertical) |
| | `d` · `Retroceso` | duplicar · borrar |

- **Un nudo se mueve entero.** Al mover el extremo de una barra, su letra o su rótula, se estiran todas las barras que llegan a él. Así se cambia la altura de un pórtico de una vez.
- **Lo que está en una barra conserva su posición en ella.** Una fuerza a un tercio de la luz sigue a un tercio cuando la barra se alarga.
- **Al borrar una barra** se borra también lo que se queda sin ella, y lo dice abajo.

En la terminal, un texto puede quedar encima de una línea. En el PDF todo se coloca para que nada se pise.

## Resolver una viga recta

`h` añade la viga al final de la Hoja, con sus datos y su nombre. La de [`viga.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/viga.sxe) queda así:

```sx-sheet
q = 6 [kN/m]
P = 15 [kN]
M = 8 [kN·m]
v = viga(7 [m], apoyo(0 [m]), apoyo(5 [m]), repartida(0.4*q, 0 [m], 3 [m], q2=q), carga(P, 4 [m], angulo=30), momento(-M, 7 [m]))
v.RA                       // 12.478 kN
```

Delante van unos comentarios que explican lo que cambia respecto al dibujo: aquí, que los apoyos se llaman por orden y `R_B` es la reacción en C, y que lleva signo menos lo que va hacia arriba o en sentido antihorario.

- **Las distancias** salen de las cotas que lleven texto y, donde no las hay, de la [escala](#la-escala). Si falta alguna, no se envía y dice cuál.
- **Una letra sin número** (`q`, `L`) va como letra, con una línea preparada para darle su valor. Hasta entonces, la viga da un error en la Hoja.
- **No se pisa nada** de la hoja: si ya tiene una `q`, la de la viga se llama `q_2`.
- **En una carga triangular o trapecial**, el valor escrito es el del extremo más alto, y el otro sale de su altura en el dibujo.
- **Solo van vigas rectas y horizontales.** No se envían pórticos, arcos, tirantes, barras inclinadas ni apoyos móviles girados, y dice por qué.

Después, la viga de la Hoja y el dibujo van por separado: un cambio en uno no pasa al otro.

## Llevarlo a LaTeX

<img src="capturas/estructuras-pdf.svg" alt="El pórtico de arriba en el PDF, con sus apoyos, cargas y cotas, los ejes de cada barra y la leyenda con el criterio de signos" width="60%">

- `p` abre el PDF, si tienes LaTeX instalado.
- `Ctrl+L` copia el código, en TikZ suelto.
- `Ctrl+E` lo guarda en un `.tex`: suelto o con macros, y como fragmento o como documento completo ([en qué se diferencian](#el-código)).

Sin abrir el editor, desde la terminal:

```console
sextant latex viga.sxe               # viga.tex, para incluirlo con \input
sextant latex viga.sxe --document    # un documento completo, listo para compilar
sextant latex viga.sxe --macros      # el mismo dibujo, con macros cortas
```

Lo más rápido para empezar es partir de un ejemplo: una viga ([`viga.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/viga.sxe)), un pórtico ([`portico.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/portico.sxe)) o un arco ([`arco.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/arco.sxe)).

## El archivo

`Ctrl+S` guarda la estructura en un archivo `.sxe`, que es texto y también se puede escribir a mano. Si Sextant se cierra sin guardar, al abrirlo ofrece recuperarla.

```json
{
"sextant_structure": 1,
"scale": "1 cm = 2 m",
"elements": [
{"kind": "bar", "start": [0, 0], "end": [5, 0]},
{"kind": "node", "at": [0, 0], "text": "A"},
{"kind": "node", "at": [5, 0], "text": "B"},
{"kind": "pinned support", "at": [0, 0]},
{"kind": "roller support", "at": [5, 0]},
{"kind": "distributed load", "start": [0, 0], "end": [5, 0], "text": "q = 4 [kN/m]"},
{"kind": "force", "at": [2, 0], "angle": -90, "text": "P"},
{"kind": "dimension", "start": [0, 0], "end": [5, 0]}
]
}
```

Las posiciones van en centímetros del papel, con la x hacia la derecha y la y hacia arriba. Los ángulos, en grados y en sentido antihorario. Nada dice a qué barra pertenece: una carga o un apoyo es de la barra sobre la que está.

| `kind` | Qué es | Además de su sitio y su `text` |
|---|---|---|
| `bar` · `tie` | barra · tirante | |
| `circular arch` · `parabolic arch` | arco de circunferencia · parabólico | `rise`, la flecha en cm |
| `node` | la letra de un nudo | |
| `hinge` | rótula | |
| `pinned support` · `roller support` · `fixed support` | apoyo fijo · apoyo móvil · empotramiento | `angle`, su giro |
| `force` | fuerza | `angle`, hacia dónde apunta; `push`, si sale del punto en lugar de llegar a él |
| `weight` | peso, siempre hacia abajo | |
| `moment` | momento, en sentido antihorario | `clockwise`, en sentido horario |
| `distributed load` | carga repartida | `q1` y `q2`, la intensidad en cada extremo, de 0 a 1; `direction`; `flipped`, al otro lado; `height`, su alto en cm |
| `dimension` | cota | `direction`: `normal`, `x` o `y`; `flipped`; `offset`, lo que se separa |
| `angle` | ángulo | `angle`, dónde empieza; `sweep`, lo que abarca |
| `guide` | línea de guía | |

- **Cargas repartidas.** `q1` y `q2` iguales dan una carga constante; con uno a 0, triangular, y con los dos distintos, trapecial. `direction` es `normal` (perpendicular a la barra), `vertical` (por metro de barra) o `projected` (por metro en horizontal). Sobre un arco va siempre en proyección horizontal.
- **Arco parabólico.** Es simétrico, con la clave en el centro, así que sus dos extremos tienen que estar a la misma altura.
- **Textos.** Se escriben como en la Hoja, con la unidad entre corchetes: `q = 4 [kN/m]`, `2a = 5 [m]`, `M_0`. Detrás puede ir un comentario entre comillas.

## La escala

Sin escala, el dibujo es esquemático y cada cota lleva el texto que escribas. Con `"scale": "1 cm = 2 m"`, una cota sin texto sale con su número. Si una cota escrita no cuadra con la escala, Sextant avisa, pero dibuja lo que has escrito.

## Lo que se coloca solo

Las letras, los textos, las cotas y las cargas buscan un hueco para no pisar nada. Si una carga repartida no cabe en su lado, se aparta; si tampoco cabe ahí, pasa al otro lado de la barra y tira de ella, que es la misma carga.

Lo que está mal puesto da un error con el nombre del elemento, y no se escribe nada: un apoyo suelto, una rótula en el aire, una carga que no toca ninguna barra o que se sale de ella.

## Los signos

La leyenda sale a la derecha o debajo del dibujo. `"legend": false` la quita, junto con los ejes de cada barra. Hay dos notaciones, y lo único que cambia entre ellas son los nombres:

- `"notation": "xz"`, la de siempre: z es perpendicular a la barra, hacia abajo en una viga. El cortante es V_z y el flector, M_y.
- `"notation": "xy"`: y es perpendicular a la barra, hacia arriba en una viga. El cortante es V_y y el flector, M_z.

[`viga`](resistencia.md#vigas) y [`seccion`](resistencia.md#secciones) usan V, M e I_z. Los signos son los mismos en los tres casos:

| En el dibujo, `xz` | En el dibujo, `xy` | En `viga` y `seccion` | Es positivo si… |
|---|---|---|---|
| N_x | N_x | `N` | es de tracción |
| V_z | V_y | `V` | gira la rebanada en sentido horario |
| M_y | M_z | `M` | tracciona la fibra de abajo de la viga |
| I_y | I_z | `I_z` | (la inercia con la que se calcula σ = M·y/I) |

Hay dos diferencias a la hora de pasar datos de un sitio a otro:

- **Los momentos aplicados.** En la leyenda son positivos los antihorarios, y `momento(...)` de `viga` es positivo en sentido horario.
- **La flecha.** La de `viga` es positiva hacia arriba; en la notación `xz`, el eje z va hacia abajo.

## El código

Los dos códigos dan el mismo dibujo. Van con sangría y divididos en bloques con su comentario (nudos, barras, cotas, cargas…), para poder retocarlos a mano.

- **TikZ suelto**, si no dices nada. No necesita ningún archivo más; el preámbulo lleva `\usepackage{tikz}` y `\usetikzlibrary{arrows.meta, bending}`.
- **Con macros** (`--macros`). Es más corto: `\apoyoFijo{A}`, `\fuerza{B}{-90}{$P$}`. El preámbulo lleva `\usepackage{sextant_estructuras}`, y Sextant copia ese archivo, `sextant_estructuras.sty`, junto al `.tex`. Sus macros solo existen dentro del entorno `estructuraplana`, así que no chocan con las tuyas. Cada una está explicada al principio del archivo.

Si en la carpeta ya hay un `sextant_estructuras.sty` distinto, por ejemplo porque lo has retocado, Sextant pregunta antes de cambiarlo, también con `--force`.
