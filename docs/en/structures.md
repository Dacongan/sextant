# Structures

*(Since v1.5.0.)* `sextant latex beam.sxe` draws in LaTeX a beam, a frame or an arch with its supports, its loads and its dimensions, and adds the sign convention. It only draws it: it does not calculate the reactions or the internal forces. To solve a straight beam there is [`beam`](functions.md#beams).

```console
sextant latex beam.sxe               # beam.tex, to include it with \input
sextant latex beam.sxe --document    # a complete document, ready to compile
sextant latex beam.sxe --macros      # the same drawing, with short macros
```

The structure is described in an `.sxe` file, which is text. The quickest way is to start from an example: a beam ([`beam.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/en/beam.sxe)), a frame ([`frame.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/en/frame.sxe)) or an arch ([`arch.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/en/arch.sxe)).

## The file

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

[`beam`](functions.md#beams) and [`section`](functions.md#sections) use V, M and I_z. The signs are the same in all three cases:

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
