# Tour of the interface

The default theme, `sextant`, is neutral, for long hours: light gray text on an almost black background, amber for what is active and for titles, and red for errors. Everything is done from the keyboard (the mouse works too).

With `Ctrl+P` → *Theme* you can choose another. `sextant-verde` is the one of earlier versions, a classic terminal: data in phosphor green on black. Text and diagrams take the colors of the chosen theme, including ANSI ones such as `ansi-dark`, which use the colors of your terminal. The chosen theme is saved in `~/.config/sextant/config.json` and applied next time. To try one without saving it: `sextant --theme ansi-dark`. In both Sextant themes, all text has a contrast of 4.5 to 1 or more with its background, the minimum of the [WCAG](https://www.w3.org/TR/WCAG22/#contrast-minimum) (AA). Color is never the only clue: with several curves, each one has its symbol on it and in the legend. In `sextant`, the colors of the curves can also be told apart with color blindness.

Plots exported to PDF, SVG or PNG always have a white background, whatever the theme.

The language is also changed from `Ctrl+P` (see [Language](index.md#language)), and so are the digits shown in an [uncertainty](sheet.md#uncertainties), 1 or 2, and the decimal comma or point of [exported plots](plots.md#size-and-resolution-for-reports).

## The Sheet and the tools

When you open Sextant you are in the **Sheet**. The other screens are tools, and `Ctrl+P` opens them: pick one with the arrows, or type the start of its name, and press `Enter`.

| Tool | What for | From the terminal |
|---|---|---|
| [Thermodynamics](#thermodynamics) | states and saturation of a fluid, with its diagram | `sextant thermo` |
| [Psychrometrics](#psychrometrics) | moist air: states, processes and psychrometric chart | `sextant psychro` |
| [Materials](materials.md) | catalog with data sheet, filters and Ashby diagrams | `sextant materials` |
| [Periodic table](materials.md#periodic-table) | the 118 elements and their orbitals | `sextant elements` |
| [Naval engineering](#naval-engineering) | 3D hull, hydrostatics and stability | `sextant naval` |
| [Circuits](circuits.md) | draw a circuit, solve it and take it to LaTeX (from v1.2.0) | `sextant circuits` |
| [Structures](structures.md) | draw a beam, a frame or an arch and take it to LaTeX (from v1.5.0) | `sextant structures` |

Each one takes the whole screen. `Esc` goes back to the Sheet, and if you open the tool again, it is as you left it until you close Sextant. All of them can send what you have calculated or chosen to the Sheet.

## Sheet

<img src="screenshots/sheet.svg" alt="The Sheet: on the left the lines of a steam turbine (with a solved equation) and of an AC circuit, on the right the result of each line and below the full table of the state on the cursor line" width="100%">

It is a multi-line editor, as in EES: each line is calculated on its own and its result appears on the right, at the same height. It recalculates when you stop typing, and if you change a variable, the lines that depend on it are updated. Below is the full result of the line with the cursor (a steam table, the steps of RK4…). Sheets are saved in `.sx` files. They are plain UTF-8 text, and the first line (`// sx-format: 1 · Sextant 1.2.0`) gives the version of the format (2 if the sheet has [uncertainties](sheet.md#uncertainties)); the editor does not show it. If you open a sheet saved with a newer Sextant, the app warns you. `.sx` files without that line, from earlier versions, open just the same.

<img src="screenshots/systems.svg" alt="The Sheet solved with Ctrl+R: a turbine written out of order in which the exit pressure is iterated inside state(), and two complex mesh currents; on the right the value of each line and below the solution table, the blocks and the residuals" width="100%">

With `Ctrl+R`, the whole Sheet is solved as a system of equations, in any order, as in EES. Below are the solution table, the blocks in the order they were solved and the maximum residual. See [Systems of equations](sheet.md#systems-of-equations-ctrlr).

<img src="screenshots/menu.svg" alt="Function menu opened with Ctrl+F over the Sheet: on the left the categories, in the middle the Thermodynamics functions and on the right the state form, with the substance, the property to calculate, two values with their unit and the preview of the enthalpy" width="100%">

`Ctrl+F` opens the **function menu**, so you do not have to remember names or arguments. Functions are grouped by category (Thermodynamics, Psychrometrics, Complex numbers, Three-phase, Systems, Calculus, ODEs, Laplace, Statistics, Naval, Sections, Beams, Stresses, Buckling, Materials, Chemistry, Plots and Units), each with its description. Picking one shows its form, with a box per argument, and below it the **preview** of the result, calculated as in the Sheet and with its variables. `Enter` writes a normal line in the Sheet, below the cursor, which you can edit and save, such as `r1 = pol(Z)`. Thermodynamics and Psychrometrics have a form of their own: substance (with the catalog, `Ctrl+L`), property to calculate, two values with their unit and reference state, which gives for example `h1 = state('Water', P=10 [bar], T=300 [C]).h`.

### Unsaved changes

A dot (●) next to the file name, at the bottom, means there are unsaved changes. If you quit (`Ctrl+Q`, or *Quit* in `Ctrl+P`) or open another sheet, Sextant asks whether to save them, go on without saving or cancel. When you save with the name of a file that already exists, it asks before overwriting it.

Also, while there are unsaved changes, Sextant keeps a **recovery copy**. It is updated 2 seconds after you stop typing and, if you type without a pause, at most every 15. If Sextant closes abruptly (a power cut, the terminal window is closed…), it offers you the sheet the next time:

- **Recover** opens it as it was, with its unsaved changes. The original file does not change until you press `Ctrl+S`; if it has changed since the copy, the dialog warns you.
- **Discard** deletes the copy.
- **Not now** (or `Esc`) keeps it for the next time.

`sextant b.sx` offers only the copy of `b.sx`. Those of other sheets, and of sheets without a name, appear when you open `sextant` without a file. You can have several windows open: each one has its own copy, and sheets still open in another window are not offered.

The copies are in `~/.config/sextant/recovery/` and are deleted when you save or discard. If they cannot be written, the bottom line says so and you can go on working.

## Thermodynamics

<img src="screenshots/thermo-r134a.svg" alt="Thermodynamics with saturated R134a at −10 °C on the p-h diagram: dome, isotherm, saturated liquid and vapor in amber and the table with f, g and fg columns" width="100%">

The screen has three areas:

- **Left:** the fluid, with autocompletion and the **Catalog** button (or `Ctrl+L`), the enthalpy reference and two properties. With only one, you get saturation. Below is the numbered history.
- **Center:** the **T-s**, **p-h**, **P-v** or **h-s** diagram, with the name and unit of each axis and round tick marks (powers of 10 on p-h and P-v). With no data it already shows the saturation dome of the fluid in the box, and it changes when you pick another. With a state of that fluid, it also draws its isobar or isotherm, the active state in amber and the earlier ones with their number.
- **Right:** all the properties. In saturation, in f, g and fg columns, as in steam tables.

Pressing **Enter on the table** sends the state to the Sheet as a line that reproduces it: `e1 = state('Water', P=10 [bar], T=300 [C])  "Thermo"`. It stays written there and is saved with the sheet; then you use `e1.h`, `e1.s`… If `e1` already exists, it takes the next free name.

The **`e`** key opens the diagram you are looking at in the viewer, with the states of the history of the same fluid (or the dome alone, if there are none), and suggests saving it as `ts.pdf`, `ph.pdf`… (see [Diagrams for LaTeX](plots.md#diagrams-for-latex)).

## Psychrometrics

<img src="screenshots/psychro.svg" alt="Psychrometrics: psychrometric chart with relative humidity and enthalpy curves, four states joined by processes and the balance of the last process" width="100%">

This is the psychrometric chart (T against W), with the relative humidity curves and, if you turn them on, the lines of constant h, wet-bulb T and v. It is there from the start, at 1 atm; to see it at another pressure without calculating any state, write `altitude=1500` or `P=80 kPa` and press Enter with the values empty. Each new state is joined to the previous one, so you see the process: cooling, condensing, mixing or reheating, for example. On the right is the balance of that process per kg of dry air: sensible, latent and total q, ΔW and SHF. **Enter on the table** sends the state to the Sheet: `a1 = air(T=25, RH=50)  "Psychro"`. The **`e`** key opens the chart in the viewer, with the states at the same pressure joined in order, and suggests saving it as `chart.pdf`.

## Naval engineering

`sextant naval`, or "Naval engineering" in `Ctrl+P`, opens a separate screen with the hull in 3D, shaded and with its lines: underwater body in red, topsides in gray and a translucent sea plane. The hull comes from the table of offsets on the left, with one row per station and one column per waterline, or from the name of a matrix in the Sheet. On the right are the hydrostatics and the stability. Everything is recalculated as you type. It starts with an invented example hull.

The table of offsets can go up to the deck. The draft T says up to which waterline to calculate, and it has to be one of those in the table.

K (keel), B (center of buoyancy), G (center of gravity), M (metacenter) and F (center of flotation) are marked. With heel, the GZ arm appears too, and GM turns red if the ship is unstable.

| Key | What it does |
|---|---|
| arrows or dragging with the mouse | rotate the hull (`Shift` + arrow, in steps of 2°) or move the plans |
| `+` `-` or the wheel · `r` | zoom · back to the initial view |
| `1`-`7` | 3D hull, lines plan, body plan, half-breadth plan, sheer plan, stability (section with the GZ arm) and sectional area curve |
| `n` / `N` | highlight the next / previous station on the plans, with its data |
| `f` | full screen: removes the side panels |
| `g` / `G` | raise / lower G by 0.1 m |
| `a` / `d` | heel 1° to port / to starboard |
| `c` | centerline cut: removes the near side to see the inside |
| `l` | only the lines, without filling |
| `m` | move the sea |
| `t` | tables of multipliers, products and sums |
| `h` | write the calculation in the Sheet |
| `Esc` | from a box to the drawing, and from the drawing to the Sheet |

- The **lines plan** (`2`) follows the European layout: bow on the right and stations numbered from the stern, which is 0. It has the three views: sheer plan (with buttocks L1, L2…), half-breadth plan (waterlines, with their height in meters) and body plan (stern on the left and bow on the right). The title says how much the length is shortened. The half-breadth plan (`4`) and the sheer plan (`5`), when large, are split into stern (top) and bow (bottom) so that the hull is hardly distorted.
- The 3D hull is drawn to scale, with the shapes smoothed between the points of the table of offsets. The calculations use only the points.
- GZ = GM·sin φ is only valid for small angles of heel: above 10° a warning appears, and [`gz_curve`](naval.md#gz-curve-at-large-angles) in the Sheet covers that. The ship is assumed to have no trim.
- With ANSI themes the hull is drawn with lines only.

## Terminal size

Sextant adapts to the terminal and works from about 60 columns and 20 rows; with 120×36 or more you see everything at once.

- **Finding a function**: with the menu open, start typing and those of every category appear.
- **Function menu**: with fewer than 116 columns, the list only shows the names (the description is in the form). With fewer than 72, you see either the lists or the form: `Enter` goes to the form and `Esc` goes back.
- **Thermodynamics and Psychrometrics**: with fewer than 116 columns, the table goes below the diagram. If there are also fewer than 36 rows, you see one of the two: calculating shows the table, and `Ctrl+T` switches.

## Keyboard

| Key | Action |
|---|---|
| `Enter` | calculates (in the Sheet, a new line: it calculates on its own) |
| `Tab` / `Shift+Tab` | goes to the next or previous box |
| `Ctrl+S` (in the Sheet) | saves the sheet to an `.sx` |
| `Ctrl+R` (in the Sheet) | ▶ Solve: solves the whole sheet as a system of equations |
| `Ctrl+O` (in the Sheet) | opens an `.sx`; if there are unsaved changes, it asks first |
| `Ctrl+G` (in the Sheet) | opens the plot of the cursor line in the viewer, also that of a parametric table (`sweep`) |
| `Ctrl+L` (in the Sheet) | exports the sheet to LaTeX, as a fragment or as a complete document |
| `Ctrl+F` (in the Sheet) | function menu: pick one, fill in its form and `Enter` writes it in the Sheet |
| `Tab` (in the Sheet, after the start of a name) | completes the name of the function and shows its arguments |
| `Enter` on the table (Thermodynamics, Psychrometrics) | sends the state to the Sheet |
| `e` (Thermodynamics, Psychrometrics) | opens the diagram in the viewer to export it to PDF, SVG or PNG |
| `Ctrl+T` (Thermodynamics, Psychrometrics, in small terminals) | switches between the diagram and the table |
| `Ctrl+L` (in the substance box of Thermodynamics or of the function menu) | opens the substance catalog |
| `Ctrl+P` | tools and settings: type the name of a tool to open it, *Theme* to change the theme, *Language* to change the language or *Uncertainty* to see it with 1 or 2 digits |
| `Esc` (in a tool) | goes back to the Sheet |
| `Ctrl+Q` | quits the app; if there are unsaved changes, it asks first |

No action needs the function keys or `PgUp`/`PgDn`, which on a Mac require `fn`. If you have them at hand, `F2` is the same as `Ctrl+R`, `F3` as `Ctrl+T` and `F4` as `Ctrl+L`. On a Mac, `Ctrl` is the `control` key, not `cmd`.
