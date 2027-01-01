# Estructuras

*(Desde la v1.5.0.)* `sextant latex viga.sxe` dibuja en LaTeX una viga, un pórtico o un arco con sus apoyos, sus cargas y sus cotas, y añade el criterio de signos. Solo lo dibuja: no calcula las reacciones ni los esfuerzos. Para resolver una viga recta está [`viga`](resistencia.md#vigas).

```console
sextant latex viga.sxe               # viga.tex, para incluirlo con \input
sextant latex viga.sxe --document    # un documento completo, listo para compilar
sextant latex viga.sxe --macros      # el mismo dibujo, con macros cortas
```

La estructura se describe en un archivo `.sxe`, que es texto. Lo más rápido es partir de un ejemplo: una viga ([`viga.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/viga.sxe)), un pórtico ([`portico.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/portico.sxe)) o un arco ([`arco.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/arco.sxe)).

## El archivo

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
