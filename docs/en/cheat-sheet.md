# Cheat sheet

What you will use most. You can print it.

## Writing in the Sheet

| Write | What it does |
|---|---|
| `P1 = 10 [bar]` | a value with its unit |
| `P1 [kPa]` | converts it to another unit |
| `W = m*(h1 - h2) [kW]` | the result, in the unit you want |
| `V = 230 ± 2 [V]` | with uncertainty (also `+/-`) |
| `T1 = 20 [C]` · `dT = 60 [K]` | a temperature · a temperature difference |
| `"text"` · `// text` | comments |
| `I = [1, 2, 3] [A]` | a column of data |
| `A = [2 1; 1 3]` | a matrix |
| `3+4j` · `rect(230 [V], 30)` | complex numbers: rectangular · magnitude and angle |
| `2^3` · `sqrt(x)` · `ln(x)` | power, square root and natural logarithm |
| `sin(30 [deg])` · `acos(0.8) [deg]` | angles in degrees |

## Keys

| Key | What it does |
|---|---|
| `Ctrl+F` | function menu |
| `Tab` | completes a name |
| `Ctrl+R` | solves the sheet as a system of equations |
| `Ctrl+G` | opens the plot on the line |
| `Ctrl+P` | tools, theme and language |
| `Ctrl+S` · `Ctrl+O` | save · open |
| `Ctrl+L` | export to LaTeX |
| `Esc` · `Ctrl+Q` | back to the Sheet · quit |

## Solving with Ctrl+R

| Write | What it does |
|---|---|
| `W = m*(h1 - h2)` | an equation; they go in any order |
| `T2 ~ 300 [C]` | initial value |
| `0 <= x2 <= 1` | limits |
| `sweep(P1, 1 [bar], 9 [bar], eta)` | table of η for several values of P1 |

## Functions

| For | Write | More |
|---|---|---|
| State of a fluid | `e = state('Water', P=10 [bar], T=300 [C])`, then `e.h`, `e.s`… | [Thermodynamics](thermodynamics.md) |
| Saturation | `sat('R134a', T=-10 [C])` | [Thermodynamics](thermodynamics.md#saturation-a-single-property) |
| Moist air | `air(T=30, RH=50)` | [Psychrometrics](psychrometrics.md) |
| Impedances in parallel | `par(10, 5j, -8j)` | [Electricity](electricity.md) |
| Complex power | `power(U, I)` | [Electricity](electricity.md) |
| Symbolic equations | `solve(x^2 - 2*x - 4, x)` | [Systems](calculus.md#systems) |
| Linear system with steps | `gauss(A, b)` | [Matrices](calculus.md#matrices) |
| Derivative · integral | `diff(sin(x), x)` · `integral(exp(-x), 0, inf)` | [Calculus](calculus.md#calculus) |
| Differential equation | `ode("y'' + 4*y = 0")` · `rk4(x + y, 0, 1, 0.1, 0.5)` | [ODEs](calculus.md#odes) |
| Laplace | `laplace(exp(-2*t))` | [Laplace](calculus.md#laplace) |
| Least-squares line | `f = fit_linear(x, y)`, then `f.m`, `f.b` | [Statistics](statistics.md) |
| Section of a beam | `s = section(rectangle(12 [cm], 1 [cm]))` | [Sections](strength.md#sections) |
| Beam | `beam(8 [m], support(0 [m]), support(8 [m]), load(20 [kN], 4 [m]))` | [Beams](strength.md#beams) |
| Stresses at a point | `mohr(80 [MPa], -20 [MPa], 30 [MPa])` | [Stresses](strength.md#stresses) |
| Hydrostatics | `hydrostatics(Y, hx=10 [m], hz=1 [m])` | [Naval](naval.md) |
| Plot | `plot(sin(x), (x, 0, 2*pi))` | [Plots](plots.md) |

The rest is in the [function index](functions.md).

## From the terminal

| Command | What it does |
|---|---|
| `sextant` · `sextant sheet.sx` | opens the Sheet · opens that file |
| `sextant calc "2+2"` | a result straight away |
| `sextant thermo Water P=10bar T=300C` | a state |
| `sextant units "250 MPa" ksi` | converts a unit |
| `sextant solve sheet.sx` | solves a sheet |
| `sextant latex sheet.sx` | exports it to LaTeX |
| `sextant report sheets/` | values to cite in your document |
| `sextant --help` | help, with examples |
