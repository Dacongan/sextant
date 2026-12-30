# 2D and 3D plots

`plot` draws in the terminal and, with `file=`, saves the plot to PDF, SVG or PNG (white background, ready for LaTeX). With one variable the plot is 2D and with two it is a 3D surface `z = f(x, y)`. If you do not give the range, it goes from -10 to 10.

| Type | Result |
|---|---|
| `plot(sin(x), cos(x), (x, 0, 2*pi))` | two curves on the same plot |
| `plot(sin(x)*cos(y), (x, -3, 3), (y, -3, 3))` | 3D surface, in the classic view (elevation 30°, azimuth -60°) |
| `plot(rk4(y, 0, 1, 0.2, 1), euler(y, 0, 1, 0.2, 1))` | the points of each method and the exact solution |
| `plot(rk4_sys("y'' + 4*y = 0", 0, [1, 0], 0.2, 5))` | each unknown of the system (y1 and y2) with its exact solution |
| `plot(ode("y'' + 4*y = 0", "y(0)=1, y'(0)=0"), (x, 0, 5))` | the solution from `dsolve` |
| `plot(I, V)` | data: the points of two columns, with their error bars if they have ± |
| `plot(I, V, f)` | also the line of `f = fit_linear(I, V)` |
| `plot(x^2 - y^2, (x, -1, 1), (y, -1, 1), view=(20, 45), file="saddle.pdf")` | exports in 3D with the view you choose |

With data, the columns go in pairs, x and y: `plot(t, V1, t, V2)` draws two series, in the units of the first one. The axes show the name and unit of their columns; `xlabel='current [A]'` and `ylabel=` change them. The bars are the total uncertainty, that of each reading and that of `common(...)`. In the terminal, a bar shorter than the point cannot be seen; in the PDF, it can.

In the Sheet, a plot shows as "▸ 2D plot" and `Ctrl+G` opens it in a **viewer**; in the CLI, `sextant plot "…"` opens the same viewer (`sextant calc "plot(…)"` prints it as text).

| Key (in the viewer) | Action |
|---|---|
| `←` / `→` | rotates the azimuth by 10° (with `Shift`, 1°) |
| `↑` / `↓` | changes the elevation by 10° (with `Shift`, 1°) |
| `r` | goes back to the classic view |
| `e` | exports to PDF, SVG or PNG with the view on screen; `Tab` picks the [size and dpi](#size-and-resolution-for-reports) |
| `Esc` | closes the viewer (type `ans` to open it again) |

Below you see the current view as `view=(elev, azim)`, to repeat it later in `plot(..., view=(...))`. In the terminal the surface is a transparent mesh; in the PDF, a shaded surface.

## Size and resolution for reports

Plots are saved as journal figures: 9 pt Times, thin lines, inward ticks and colors that can also be told apart in black and white (each curve has its own line style). The size and resolution go after the file name:

| Type | Saves |
|---|---|
| `file='g.pdf'` | 12 × 8 cm, which fits the text width of a LaTeX document |
| `file='g.pdf 12x6'` | 12 × 6 cm (with `in`, inches: `6x4in`) |
| `file='g.pdf 1x1'`, `4x3`, `16:9` | a ratio, 12 cm wide; `1x1` is square |
| `file='g.png 12x6 600dpi'` | PNG at 600 dpi (300 by default) |
| `file='g.pdf comma'` | decimals with a comma, 0,5; with `point`, 0.5 |
| `file='12x6 comma'` | nothing: without a file name, it is for when the sheet is exported with [`sextant report`](report.md) |

It works in any `file=` (`plot`, `diagram`, `fit_plot`, `sweep`), in `--file "ts.pdf 12x6"` in the CLI and in the box of the viewer. Numbers below 5 are a ratio; `4x4cm` is centimeters.

**Comma or point**: by default, decimals have a point. With `Ctrl+P` → *Plots with a decimal comma*, every plot you export from then on has a comma. In the terminal they always have a point, as in the Sheet.

The file has exactly the size you asked for, so in LaTeX you place it without scaling and the text keeps its size:

```latex
\begin{figure}[ht]
  \centering
  \includegraphics{g.pdf}
  \caption{Efficiency against boiler pressure.}
\end{figure}
```

For LaTeX, PDF is better: it is vector graphics and dpi do not matter. PNG is for Word or the web.

## Diagrams for LaTeX

The Thermodynamics and Psychrometrics diagrams use the same exporter, on a white background:

- **Thermodynamics** (T-s, p-h with logarithmic P, P-v log-log and h-s): the dome in gray, the isobar or isotherm of each state with its label and the numbered states.
- **Psychrometrics**: relative humidity from 10 to 100 %, lines of constant h, wet-bulb T and v in light gray, the W axis on the right as in ASHRAE charts, and the states numbered and joined by the processes.

| From | How |
|---|---|
| the Sheet | `diagram(s1, s2, 'p-h')`, `diagram(a1, a2, a3)`; without states, `diagram('p-h', fluid='R134a')` (the dome alone) or `diagram('psychro')`, `diagram(altitude=1500)` (the empty chart); `file='ts.pdf'` saves it and `Ctrl+G` opens it in the viewer |
| the screens | the `e` key in Thermodynamics or Psychrometrics |
| the CLI | `sextant thermo water P=10bar T=300C --diagram p-h --file ph.pdf`, `sextant psychro T=30 RH=50 --file chart.pdf` (without `--file`, `--diagram` opens it in the viewer) |

In Thermodynamics, a `sat(...)` counts as two states (saturated liquid and vapor). Mixing different fluids, references or pressures in one diagram gives an error. In Psychrometrics, `join=False` leaves the points unjoined.
