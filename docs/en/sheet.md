# Sheet: line-by-line calculation

As you type, lines are calculated from top to bottom: a variable is used in the lines below the one that defines it. To write the equations in any order, `Ctrl+R` solves the sheet as a system (see [Systems of equations](#systems-of-equations-ctrlr)).

To start from a complete sheet, open one of the [example sheets](index.md#example-sheets).

| Type | What it does |
|---|---|
| `P1 = 10 [bar]` | assigns; units **always go in brackets** |
| `cp = 4.18 [kJ/kg·K]` | compound units, with `·`, `*` or `/` |
| `P1 [bar] = 10` | the same as `P1 = 10 [bar]` |
| `P1 [kPa]` | shows P1 in kPa |
| `P1*convert('bar', 'psi')` | multiplies by the conversion factor, as in EES ([more](units.md#changing-units)) |
| `W = m*(h1 - h2) [kW]` | a bracket at the end of the line applies to the whole result |
| `"comment"` or `// comment` | comments, as in EES |
| `sat('R134a', T=-10 [C])` | the text of the arguments goes in single quotes |
| `ans` | the result of the previous line |
| `P_1 * V_1 [m^3] = W_12` | solves for the only unknown (see below) |
| `Ctrl+R` | solves the whole sheet as a system of equations, in any order (see below) |
| `T2 ~ 300 [C]` | initial value of T2 for solving the system |
| `0 <= x2 <= 1`, `x2 >= 0` | limits of x2 |
| `sweep(P1, 1 [bar], 9 [bar], eta)` | [parametric table](#parametric-tables-sweep): solves the sheet for several values of P1 |
| `V = 230 ± 2 [V]` or `V = 230 +/- 2 [V]` | value with [uncertainty](#uncertainties), propagated to the results |

- Since units only go in brackets, `m`, `s`, `h`, `g`, `V`, `A`, `t` or `K` can be variables without clashing with meter, second, hour, gram, volt, ampere, tonne or kelvin.
- **Temperatures:** `[C]`, `[ºC]` and `[°C]` are absolute temperatures in °C, so `10 [C]` is 283.15 K. **A temperature difference (ΔT) is written in `[K]`**: `dT = 10 [K]`. Inside a compound unit, C is a difference: `[kJ/kg·C]` is the same as `[kJ/kg·K]`. On the other hand, `[F]` is farad; Fahrenheit is written `[ºF]` or `[°F]`.
- **Percentages:** a written number is already in %: `50 [%]` is 50 %. A calculation is converted to %: `W/Q [%]`, `sqrt(0.0625) [%]` (25 %) or `s4.x [%]`. The same goes for `[ppm]`. The relative humidity of `air(...)` already goes from 0 to 100, so `a1.RH [%]` is 50 %; if you store it in another variable first, do not add `[%]` to it.
- **Unit after the name:** `phi [deg] = 30` is the same as `phi = 30 [deg]`, and `V [L] = W/P` gives V in liters. If there is an unknown on the right (`W [kJ] = P*V` without knowing P), the line is an equation and is solved for it.
- Double quotes are comments, except inside the parentheses of a call, where they are text: `ode("y'' + 4*y = 0", "y(0)=1, y'(0)=0")  "oscillator"` has two texts and a comment. Text can also go in single quotes (`state('Water', P=P1, x=0)`). Since `//` starts a comment, there is no floor division.

What you can write on each line (it also works in `sextant calc "…"`):

| Type | Result |
|---|---|
| `2^3` or `2**3` | `8` (`^` is power) |
| `3+4j` or `3+4*j` | complex number |
| `sqrt(-4)` | `2j  =  2.0000 ∠ 90.00°` |
| `a = 5` and on another line `a*2` | `10` |

- **Functions:** `sqrt exp log ln log10 sin cos tan asin acos atan sinh cosh tanh abs degrees radians`.
- **Constants:** `pi e j`.
- **Symbols:** `x y z t s`.
- **Angles:** those of `pol` and `rect` are in **degrees**. `sin`, `cos`, etc. work in **radians**, as usual: `sin(radians(30))` or, in the Sheet, `sin(30 [deg])`.
- **Arcs in degrees** (only in the Sheet): `asin`, `acos`, `atan` and `atan2` with `[deg]` right after them are converted to degrees: `atan(1) [deg]` is 45° and `phi = acos(0.8) [deg]`, 36.87°. With any other calculation, `[deg]` only sets the unit. If you store the arc in a variable first (`a = atan(1)`) or multiply it (`2*atan(1)`), use `degrees(a)` instead of `a [deg]`.

## Variable names

In the results column, the panel below and the solution table, names look as they are written by hand, EES style. Only their appearance changes: in the Sheet and in `.sx` files they are written the same.

| Type | You see |
|---|---|
| `Q_1`, `T_12`, `m_dot_1` | Q₁, T₁₂, ṁ₁ (numbers, as subscripts) |
| `W_net`, `T_sat`, `h_fg`, `P_low` | W net, T sat, h fg, P low (letters, at normal size and dimmed) |
| `Q_dot`, `Q_dot_in`, `W_dot_net` | Q̇, Q̇ in, Ẇ net (rate dot) |
| `x_ddot`, `x_bar`, `v_hat` | ẍ, x̄, v̂ |
| `eta_th`, `rho`, `omega`, `OMEGA` | η th, ρ, ω, Ω (Greek letters: lowercase gives lowercase) |
| `Delta_T`, `DELTA_h_1` | ΔT, Δh₁ (Δ goes in front of what follows) |

In the table, the space marks the text that is dimmed in the app: `W_net` looks like a W followed by "net" in a softer shade of the same color, with no space or underscore.

- Only numbers become subscripts. A subscript with letters (`W_net`, `h_2s`) is written at normal size and dimmed, because letters as subscripts are hard to read and Unicode does not have them all.
- Several subscripts are separated by commas: `T_in_1` looks like T and "in,1" dimmed.
- Errors, solver notes and limits have no dimming: there you see the underscore (`η_th`, `Q̇_in`).
- Without an underscore there is no subscript: `P1` looks like P1.
- The dot, the bar and the hat only go over a single letter: `Vol_dot` looks like Vol and "dot" dimmed.

## Solving for one unknown

If a line is an equation with **only one variable without a value**, Sextant solves for it and stores it:

```
P_1 = 5 [bar]
W_12 = 30 [kJ]
P_1 * V_1 [m^3] = W_12      → V₁ = 0.06 m³   ⚠ solved
Q = m*cp*(T_2 - T_1)        → T_2 in °C if T_1 is in °C
```

- The column marks each solved line with "V₁ = … ⚠ solved", so that a misspelled name does not pass for an unknown without you noticing.
- **Units**: before solving, Pint checks that the two sides are compatible; if not, the error says what each side gives. The unit of the unknown comes from dimensional analysis. To ask for another one, put the bracket next to the unknown: `V_1 [L]`. A bracket after a number is still the unit of the number (`= 30 [kJ]`).
- **How it solves**: with the quantities in SI, first exactly with SymPy and, if there is no analytical solution, numerically with SciPy (it tells you). If there are several solutions (`x^2 = 4`), it shows them all and assigns the positive one.
- `W = P*V` with `W` already defined is also an equation (it solves for `V`); with `W` undefined it is a normal assignment.
- With two or more unknowns, the line is part of a system: `Ctrl+R` solves it (next section).

## Systems of equations (Ctrl+R)

As you type, the lines that depend on something with no value yet (defined further down, or an unknown of several equations) are marked with `⧗ system · Ctrl+R`. Pressing `Ctrl+R` (or `F2`) solves the whole sheet at once, as in EES:

```
"Turbine: what exit pressure gives 3 MW?"
3 [MW] = m*(h1 - h2)                    → P2 = 0.14117 bar
h2 = state('Water', P=P2, s=s1).h       → h2 = 2301.6 kJ/kg
h1 = state('Water', P=P1, T=T1).h       → h1 = 3051.6 kJ/kg
s1 = state('Water', P=P1, T=T1).s       → s1 = 7.1246 kJ/kg·K
m = 4 [kg/s]                            → m = 4 kg/s
P1 = 10 [bar]                           → P1 = 10 bar
T1 = 300 [C]                            → T1 = 300 °C
P2 ~ 1 [bar]                            → ~ 1 bar  initial value
0.01 [bar] <= P2 <= 10 [bar]            → limits  ✓ within limits
P2 [kPa]                                → 14.117 kPa
```

- **Each line with `=` is an equation**, including `P1 = 10 [bar]`. On its right is the variable it solves (with its name if it is not the one on the left: `P2 = 0.14117 bar`). Lines without `=` (`P2 [kPa]`, `plot(...)`) are calculated afterwards, with the solution.
- **Blocks**: Sextant looks at which variables appear in each equation, splits the system into the smallest blocks that have to be solved together and solves them in order. A block with one equation is solved directly (SymPy or SciPy); a larger one is solved with `scipy.optimize` (`root` and, if it does not converge, `least_squares`). If there are too many or too few equations, the error says which ones.
- **Initial values and limits**: `T2 ~ 300 [C]` gives the starting point; `0 <= x2 <= 1`, `x2 >= 0` or `x2 <= 1` give the limits. An unknown that is an argument of `state`, `water`, `sat`, `ideal_gas` or `air` (`P=P2`) starts from 1 in the unit of that argument (1 bar, 1 °C…) and comes out in it. If it does not get there, mostly with h and s, the error asks for an **initial value** with its unit: `h2 ~ 2900 [kJ/kg]`. One is also needed inside a calculation (`P=2*P2`). The solution comes out in the unit of the initial value.
- **Units**: before iterating, Pint checks each equation and the error says which line does not match. An unknown comes out in the unit next to it (`V_1 [L]`), in that of its initial value or in the one deduced from the equation.
- **Complex numbers**: unknowns can be complex (mesh currents in AC); internally they are split into real and imaginary parts.
- **Thermodynamics in the equations**: `state('Water', P=P2, s=s1).h`. Any Sextant function works.
- Below are the solution table, the blocks in order and the maximum residual. If something fails, the line is marked in red and the footer says why. When you type again, the sheet goes back to live calculation.
- In a system, `x`, `y`, `z`, `t` and `s` are unknowns like any other variable, not SymPy symbols.
- **From the terminal**: `sextant solve cycle.sx` shows the solution without opening the interface.

## Uncertainties

!!! formula "In formulas"

    Sextant recalculates the sheet with each value $x_i$ moved by its uncertainty $u_i$, and combines how much the result $y$ changes:

    $$u_y = \sqrt{\sum_i \left(\frac{y(x_i + u_i) - y(x_i - u_i)}{2}\right)^2}$$

A measured value is written with its uncertainty, and Sextant propagates it to everything that depends on it, while you type and with `Ctrl+R`:

```
V = 230 ± 2 [V]             → V = 230 ± 2 V
R = 50 ± 1 [ohm]            → R = 50 ± 1 Ω
P = V^2/R [W]               → P = 1060 ± 30 W
```

With the cursor on the line of `P`, the panel below says what each value contributes: R, ± 20 W (57 %); V, ± 20 W (43 %). To improve the result, what helps most is measuring R better.

| Write | It is |
|---|---|
| `V = 230 ± 2 [V]`, `V = (230 ± 2) [V]` or `V [V] = 230 ± 2` | 230 V, with ± 2 V |
| `V = 230 +/- 2 [V]` | the same, without looking for the ± sign on the keyboard |
| `V = 230 [V] ± 1 [%]` | 1 % of the value: ± 2.3 V |
| `L = 2 [m] ± 5 [mm]` | each number with its unit |
| `T1 = 25 ± 0.5 [C]` | 25 °C, with ± 0.5 °C |

- **`±` only goes in an input value**, on a line `name = number ± number`. The other lines use the variable. Careful with `+-`: `230 +- 2` is a subtraction and gives 228.
- **A single bracket at the end belongs to both numbers**: `230 ± 1 [%]` is 230 % with ± 1 %. With two, `230 ± 1 [%] [V]` is 230 V with ± 1 %, the same as `230 [V] ± 1 [%]`. If the value is already in %, `50 [%] ± 2 [%]` goes from 48 % to 52 %.
- **How it is calculated**: the sheet is repeated with each input at its value plus u and minus u. Half the difference is what that input contributes, and the contributions add up in quadrature: u² = u₁² + u₂² + … This is the numerical method of the [GUM](https://www.bipm.org/en/committees/jc/jcgm/publications) guide (JCGM 100:2008, clause 5.1.3), and it works for any function, including those of CoolProp and systems of equations.
- **The inputs have to be independent.** If two measurements share an error (the same badly calibrated thermometer), the result is not valid. A variable that appears several times, however, is handled well: `V - V` gives 0 ± 0.
- **Every ± has to mean the same thing**: all standard uncertainties, or all with the same confidence level. The result has that same meaning.
- **Rounding**: the uncertainty has 1 significant figure, and the value is rounded to the same place: `1060 ± 30 W`. With `Ctrl+P` → *Uncertainty with 2 digits* it shows `1058 ± 28 W`, and the choice is saved for next time. Very large or very small numbers use an exponent: `(1.23 ± 0.01)e6`. This is only what is shown: nothing is rounded internally.
- **Warnings (⚠)**: if the result is strongly curved over that range (`x^2` with `x = 0 ± 1`) or only exists on one side (a quality that would go above 1), the uncertainty is approximate.
- Only **real numbers** have it. A state, a matrix or a complex number come out without it; ask for a number: `e1.h`, `abs(Z)`. `sweep(...)` and plots of a function use the central value; plots of data, `plot(I, V)`, draw their error bars.
- A sheet with `±` is saved with version 2 of the `.sx` format: Sextant 1.0.1 and earlier warn when opening it and do not understand those lines. With `±` in a column it is version 3, which v1.3 understands. Other sheets do not change.

The example sheet [`pump_test.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/pump_test.sx) calculates the efficiency of a pump from five measurements.

## Columns of data

A list with commas is a column, and calculations between columns go row by row, with their units:

```
V = [1.02, 2.05, 2.98] ± 0.02 [V]
I = [0.101, 0.205, 0.301] ± [0.001, 0.002, 0.003] [A]
R = V/I                          → [10.1 ± 0.2, 10.0 ± 0.1, 9.9 ± 0.1] Ω
mean(R)                          → 10.0 ± 0.1 Ω
data_table(V, I, R)              the table, also in LaTeX
f = fit_linear(I, V)             the line, with its units
plot(I, V, f)                    the points with their error bars, and the line
```

| Write | It is |
|---|---|
| `V = [1.02, 2.05] ± 0.02 [V]` | the same uncertainty in every row |
| `V = [1.02, 2.05] ± [0.02, 0.03] [V]` | one per row |
| `V = [1.02, 2.05] ± 1 [%] [V]` | 1 % of each value |
| `V = [1.02, 2.05] ± common(0.01) [V]` | that of the instrument, the same in every row; also `common(1 [%])` |
| `V = [1.02, 2.05] ± 0.02 ± common(0.01) [V]` | that of each reading and that of the instrument |
| `d = columns('test.csv')` | a CSV with the headers `V [V]`, `u(V) [V]` and `u_common(V) [V]`: `d.V` already has its unit and its ± |

- **The uncertainty of each reading is independent** of the other rows: in the mean of n values it goes down as 1/√n. **That of the instrument, `common(...)`, does not**: it moves every row at once, so the mean does not reduce it and a difference such as `V - V[0]` cancels it. A `common(1 [%])` is a scale error: it stretches or shrinks every value in the same proportion, and cancels in `V/V[0]`.
- **Two columns measured with the same instrument do not share their error.** If `V1` and `V2` come from the same voltmeter and both have `common(...)`, Sextant treats them as two different instruments, and in `V1 - V2` or `V1/V2` the uncertainty comes out larger than it is. For it to cancel, put both measurements in the same column.
- **`data_table`** rounds each value according to its uncertainty. `data_table(V, I, digits=2)` shows 2 digits in that table only, and `names=['U', 'I']` changes the headings.
- **Plots, weighted fits and `data_table` need the column to have a name**: in `plot(t, V/I)` the ± of `V/I` is not known, and a warning says so. Write `R = V/I` first. Columns that depend on an unknown of `Ctrl+R` or on a weighted fit have no bars either.
- **A missing value** in a CSV shows as “—” and is not filled in. `mean`, `sum`, `max` and `min` give an error if one is missing; `describe`, the fits and the plots say how many rows do not count.
- Matrices with semicolons keep their product: `[1 2; 3 4]*[5; 6]`.
- **Up to v1.2.0, `[1, 2]*2` repeated the list** and `[1, 2] + [3, 4]` joined them, as in Python. Now they give `[2, 4]` and `[4, 6]`.

The weights of a fit and the standard error are in [Statistics](statistics.md), and the bars, in [Plots](plots.md). The example sheet [`ohms_law.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/ohms_law.sx) puts it all together, with made-up data.

## Parametric tables (sweep)

`sweep(variable, start, stop, results…)` solves the whole sheet for several values of one input and makes a table, like the parametric tables of EES. It is calculated with `Ctrl+R` (or with `sextant solve sheet.sx`):

```
P_high = 30 [bar]
…
sweep(P_high, 10 [bar], 100 [bar], eta, x_4, n=10)      → ▸ table of 10 points
```

- With the cursor on that line, the table appears in the panel below and **`Ctrl+G` plots it** in the viewer. The plot has the first result and those with the same unit.
- The input has to be written in the sheet with its value (`P_high = 30 [bar]`). The sweep does not change it: the rest of the sheet keeps the written value.
- Results can be variables or expressions, in the unit you want: `m [kg/h]`, `abs(I1) [A]`.
- `n=20` changes the number of points (10 by default).
- `file='table.csv'` saves the table, and `file='plot.pdf'` (or `.svg`, `.png`), the plot.
- A point with no solution is left empty and the reason appears below the table.

The example sheet [`rankine_pressure.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/rankine_pressure.sx) sweeps the boiler pressure of a Rankine cycle.

## Exporting to LaTeX

This exports the whole sheet. To cite single values in your text, with `\sx{P}`, see [Reports in LaTeX](report.md).

`Ctrl+L` in the Sheet, or `sextant latex cycle.sx` in the terminal, writes the sheet to a `.tex` file. It is also in `Ctrl+P`. There are two forms:

- **Fragment**: to include it with `\input{cycle}` in your document. Its first comment says what your preamble needs.
- **Complete document** (`--document`): ready to compile, with a decimal point if Sextant is in English and a comma if it is in Spanish.

| In the Sheet | In LaTeX |
|---|---|
| `P = V^2/R [kW]` | the formula as you wrote it, not simplified, and its result with the unit |
| `V = 230 ± 2 [V]` | (230 ± 2) V; the results, rounded according to their uncertainty |
| `data_table(V, I, R)` | the table, with `booktabs` and `siunitx` |
| a fit | the equation with the names and units of its columns, V = (10.0 ± 0.1) Ω · I + (0.01 ± 0.03) V, the table of parameters and how it was done |
| `"comment"` | text |
| a sheet solved with `Ctrl+R` | the equations and, at the end, a table with the solution |
| `sweep(...)` | the table and its plot |
| plots and diagrams | `cycle-1.pdf`, `cycle-2.pdf`…, next to the `.tex` and already included |

- **Packages**: `amsmath`, `booktabs`, `graphicx` and `siunitx` (from 2021 or later). With `pdflatex`, also `\usepackage[T1]{fontenc}`. If there is a [section](strength.md#sections), a [beam](strength.md#beams) or a [Mohr's circle](strength.md#stresses), also `tikz`.
- **Comma or point**: in a fragment, every number follows your document. Set it with `\sisetup{output-decimal-marker={.}}`. The plots always use a point.
- **In a subfolder**: if the fragment and its plots are in `sheets/`, put `\graphicspath{{sheets/}}` in the preamble.
- **If it needs `Ctrl+R`**, the sheet is solved before exporting it.
- **Nothing is overwritten without permission**, neither the `.tex` nor the plots: the Sheet asks and the terminal wants `--force`. If you edit the `.tex` by hand, export later with another name (`-o other.tex`).
- **If a line has an error**, nothing is exported, and the message says which one.
- **Long results are summarized** in one line: a state, the steps of `gauss`, the table of `rk4`… A comment in the `.tex` says so. To show a value, ask for it in the sheet: `e1.h`.
- `P1` and `P_1` look the same, P₁. If the sheet uses both, the second one is left as you wrote it.

## Fast mode and symbolic mode

Sextant picks the mode from what you write:

```mermaid
flowchart LR
    A["You write an expression"] --> B{"Does it use x, y, z, t, s,<br/>solve, diff, integrate…<br/>or a symbolic variable?"}
    B -- no --> C["Fast mode<br/>numbers with cmath<br/>sqrt(8) → 2.8284"]
    B -- yes --> D["Symbolic mode<br/>SymPy, exact result<br/>sqrt(8)*x → 2⋅√2⋅x"]
```

- **Fast** (by default): works with numbers and gives decimal results, complex ones too. It does not load SymPy, so it answers instantly.
- **Symbolic**: gives the exact result and its approximation. If you already have a variable with the name of a symbol (for example, `z = 3+4j`), `z` counts as that variable, not as a symbol.
- **For an exact result without unknowns**, use `Rational`: `sqrt(Rational(8))` gives `2⋅√2  ≈ 2.8284`.

> **Security.** The Sheet (and `sextant calc`) rejects `import`, `open`, `exec`, names with `__` and anything outside its list of functions. Even so, it is not a sandbox: it is meant for what you write yourself, not for evaluating text that someone else gives you.
