# Structures

*Available since v1.5.0.*

An editor to draw beams, frames and arches with their supports, loads and dimensions, with the mouse or the keyboard, and take them to LaTeX with the sign convention. It only draws them: it does not calculate the reactions or the internal forces. A straight beam can be [sent to the Sheet](#solving-a-straight-beam), which solves it with [`beam`](strength.md#beams). Open it with `Ctrl+P` → *Structures* or from the terminal:

```console
sextant structures            # the editor, empty
sextant beam.sxe              # opens that structure; if it does not exist, it is created on saving
```

<img src="screenshots/structures.svg" alt="Structure editor: a gable frame with a hinge, wind on a column, a load on the rafter, a weight and its dimensions; on the right, the palette of elements and the properties of the selected load" width="100%">

It works like the [circuit](circuits.md#drawing) one: palette on the right, `/` to search, `Esc` to let go, `Ctrl+Z` to undo, and the footer shows the keys that are useful at each moment.

## Drawing

1. **Bars**: take one from the palette (or `v`) and drag from one end to the other. To continue, drag from the end of a bar: another one comes out of it.
2. **Supports, letters and hinges**: one click on the bar. Letters follow on their own (A, B, C…), and a fixed support turns to suit its bar.
3. **Loads**: force, weight and moment, with one click; a distributed load, by dragging along the bar. They come with a name (`P`, `q`), which you change in their properties to `q = 4 [kN/m]`.
4. **Dimensions**: `L` adds all the missing ones.

The cursor snaps to the ends of each bar, its middle, its thirds and every 0.5 cm, also if it is inclined or curved. Any other position is typed in the properties.

| Key | Element | Key | Element |
|---|---|---|---|
| `v` | bar | `q` | distributed load |
| `t` | tie | `P` | force |
| `c` · `C` | circular · parabolic arch | `W` | weight |
| `n` | node letter | `M` | moment |
| `r` | hinge | `l` | dimension |
| `1` · `2` · `3` | pinned · roller · fixed support | `L` | all the missing dimensions |

The angle and the guide line are taken from the palette.

You can draw in any order. If something is unfinished, such as a support that touches no bar, the line below says what it is; until it is fixed the drawing cannot be exported, but it can be saved.

## Changing what is drawn

Select an element with a click or with `Tab`. With nothing selected, the properties are those of the drawing: its [scale](#the-scale), the notation and the legend.

| With the mouse | Key | What it does |
|---|---|---|
| double click | `Enter` | go to the properties |
| drag | `m` | move; a bar takes what it carries |
| drag one end of the selected one | `e` | stretch. If it is a bar, the whole joint moves |
| | `g` · `G` · `a` | rotate 90°, the other way or to an exact angle |
| | `y` | mirror from left to right |
| | `x` | reverse: the sense of a force, a moment or a bar, or which way a load grows |
| | `o` | move a load, a dimension, a force or the curve of an arch to the other side |
| | `w` | direction of a load (perpendicular, vertical or projected) or of a dimension (parallel, horizontal or vertical) |
| | `d` · `Backspace` | duplicate · delete |

- **A joint moves as a whole.** When you move the end of a bar, its letter or its hinge, every bar that reaches it stretches. That is how you change the height of a frame in one go.
- **What is on a bar keeps its position on it.** A force at a third of the span stays at a third when the bar gets longer.
- **Deleting a bar** also deletes what is left without one, and the line below says so.

In the terminal, a text may end up on top of a line. In the PDF everything is placed so that nothing overlaps.

## Solving a straight beam

`h` adds the beam at the end of the Sheet, with its data and their names. The one in [`beam.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/en/beam.sxe) looks like this:

```sx-sheet
q = 6 [kN/m]
P = 15 [kN]
M = 8 [kN·m]
v = beam(7 [m], support(0 [m]), support(5 [m]), distributed(0.4*q, 0 [m], 3 [m], q2=q), load(P, 4 [m], angle=30), moment(-M, 7 [m]))
v.RA                       // 12.478 kN
```

Some comments go first, with what changes from the drawing: here, that the supports are lettered in order, so `R_B` is the reaction at C, and that whatever points up or turns anticlockwise has a minus sign.

- **Distances** come from the dimensions with a text and, where there are none, from the [scale](#the-scale). If one is missing, nothing is sent and it says which.
- **A letter without a number** (`q`, `L`) goes as a letter, with a line ready to give it its value. Until then, the beam gives an error in the Sheet.
- **Nothing in the sheet is overwritten**: if it already has a `q`, the one of the beam is called `q_2`.
- **In a triangular or trapezoidal load**, the written value is that of the highest end, and the other comes from its height in the drawing.
- **Only straight, horizontal beams go.** Frames, arches, ties, inclined bars and turned rollers are not sent, and it says why.

Afterwards, the beam in the Sheet and the drawing are separate: a change in one does not reach the other.

## Taking it to LaTeX

<img src="screenshots/structures-pdf.svg" alt="The frame above in the PDF, with its supports, loads and dimensions, the axes of each bar and the legend with the sign convention" width="60%">

- `p` opens the PDF, if you have LaTeX installed.
- `Ctrl+L` copies the code, as loose TikZ.
- `Ctrl+E` saves it in a `.tex`: loose or with macros, and as a fragment or as a complete document ([how they differ](#the-code)).

Without opening the editor, from the terminal:

```console
sextant latex beam.sxe               # beam.tex, to include it with \input
sextant latex beam.sxe --document    # a complete document, ready to compile
sextant latex beam.sxe --macros      # the same drawing, with short macros
```

The quickest way to begin is to start from an example: a beam ([`beam.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/en/beam.sxe)), a frame ([`frame.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/en/frame.sxe)) or an arch ([`arch.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/en/arch.sxe)).

## The file

`Ctrl+S` saves the structure in an `.sxe` file, which is text and can also be written by hand. If Sextant closes without saving, it offers to recover it the next time you open it.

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

Positions are in centimetres of paper, with x to the right and y upwards. Angles are in degrees, anticlockwise. Nothing says which bar it belongs to: a load or a support belongs to the bar it is on.

| `kind` | What it is | Besides its place and its `text` |
|---|---|---|
| `bar` · `tie` | bar · tie | |
| `circular arch` · `parabolic arch` | circular arch · parabolic arch | `rise`, in cm |
| `node` | the letter of a node | |
| `hinge` | hinge | |
| `pinned support` · `roller support` · `fixed support` | pinned · roller · fixed support | `angle`, its rotation |
| `force` | force | `angle`, where it points; `push`, if it leaves the point instead of arriving at it |
| `weight` | weight, always downwards | |
| `moment` | moment, anticlockwise | `clockwise` |
| `distributed load` | distributed load | `q1` and `q2`, the intensity at each end, from 0 to 1; `direction`; `flipped`, on the other side; `height`, in cm |
| `dimension` | dimension | `direction`: `normal`, `x` or `y`; `flipped`; `offset`, how far away it goes |
| `angle` | angle | `angle`, where it starts; `sweep`, how much it spans |
| `guide` | guide line | |

- **Distributed loads.** Equal `q1` and `q2` give a uniform load; with one at 0 it is triangular, and with two different values, trapezoidal. `direction` is `normal` (perpendicular to the bar), `vertical` (per metre of bar) or `projected` (per horizontal metre). On an arch it always goes in horizontal projection.
- **Parabolic arch.** It is symmetric, with its crown at the centre, so both ends must be at the same height.
- **Texts.** They are written as in the Sheet, with the unit in brackets: `q = 4 [kN/m]`, `2a = 5 [m]`, `M_0`. A comment in quotes can follow.

## The scale

Without a scale, the drawing is schematic and each dimension carries the text you write. With `"scale": "1 cm = 2 m"`, a dimension with no text comes out with its number. If a written dimension does not match the scale, Sextant warns you, but draws what you wrote.

## What places itself

Letters, texts, dimensions and loads look for a gap so that nothing overlaps. If a distributed load does not fit on its side, it moves away; if it does not fit there either, it goes to the other side of the bar and pulls from it, which is the same load.

Whatever is badly placed gives an error with the name of the element, and nothing is written: a loose support, a hinge in the air, a load that touches no bar or runs off it.

## Signs

The legend goes to the right of the drawing or below it. `"legend": false` removes it, along with the axes of each bar. There are two notations, and only the names change between them:

- `"notation": "xz"`, the default: z is perpendicular to the bar, downwards on a beam. The shear force is V_z and the bending moment, M_y.
- `"notation": "xy"`: y is perpendicular to the bar, upwards on a beam. The shear force is V_y and the bending moment, M_z.

[`beam`](strength.md#beams) and [`section`](strength.md#sections) use V, M and I_z. The signs are the same in all three cases:

| In the drawing, `xz` | In the drawing, `xy` | In `beam` and `section` | It is positive if… |
|---|---|---|---|
| N_x | N_x | `N` | it is tension |
| V_z | V_y | `V` | it turns the slice clockwise |
| M_y | M_z | `M` | it puts the bottom fibre of the beam in tension |
| I_y | I_z | `I_z` | (the second moment of area in σ = M·y/I) |

There are two differences to watch when taking data from one to the other:

- **Applied moments.** In the legend the positive ones are anticlockwise, and `moment(...)` in `beam` is positive clockwise.
- **Deflection.** That of `beam` is positive upwards; in the `xz` notation, the z axis goes downwards.

## The code

Both codes give the same drawing. They are indented and split into commented blocks (nodes, bars, dimensions, loads…), so that you can touch them up by hand.

- **Loose TikZ**, by default. It needs no other file; the preamble has `\usepackage{tikz}` and `\usetikzlibrary{arrows.meta, bending}`.
- **With macros** (`--macros`). It is shorter: `\apoyoFijo{A}`, `\fuerza{B}{-90}{$P$}`. The preamble has `\usepackage{sextant_estructuras}`, and Sextant copies that file, `sextant_estructuras.sty`, next to the `.tex`. Its macros only exist inside the `estructuraplana` environment, so they do not clash with yours. Their names are in Spanish in both languages, and each one is explained at the top of the file.

If the folder already has a different `sextant_estructuras.sty`, for example because you touched it up, Sextant asks before replacing it, even with `--force`.
