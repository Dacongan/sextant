---
hide:
  - navigation
---

<div class="sx-hero" markdown>

# Sextant

An engineering calculator for the terminal. Write the equations as you would on paper, with their units, and get the result and the steps.

[First steps](first-steps.md){ .md-button .md-button--primary }
[Tutorials](tutorials.md){ .md-button }
[Cheat sheet](cheat-sheet.md){ .md-button }

</div>

```console
pipx install sextant-eng
```

<img src="screenshots/thermo.svg" alt="Thermodynamics in Sextant: water dome on the T-s diagram, three marked states and the property table" width="100%">

<div class="grid cards" markdown>

-   :material-console-line: **[The Sheet](sheet.md)**

    Each line is calculated as you type. `Ctrl+R` solves it all as a system of equations.

-   :material-thermometer-lines: **[Thermodynamics](thermodynamics.md)**

    States, saturation, tables and diagrams for 240 fluids, and moist air.

-   :material-sine-wave: **[Electricity](electricity.md)**

    Phasors, three-phase loads and a [circuit editor](circuits.md) that solves them.

-   :material-bridge: **[Strength](strength.md)**

    Sections, beams, Mohr's circle and buckling, with their steps.

-   :material-function-variant: **[Mathematics](calculus.md)**

    Integrals, differential equations, matrices, Laplace and [statistics](statistics.md).

-   :material-file-document-outline: **[LaTeX](report.md)**

    The numbers from your sheet, inside your report and always up to date.

</div>

Sextant is a calculator for engineering work in the terminal: quick lookups (the enthalpy of steam at 10 bar and 300 °C, the water condensed in a cooling coil, operations with impedances) and heavier calculations (a system of equations with thermodynamic properties inside). The maths is done by established libraries (SymPy, NumPy/SciPy, CoolProp, Pint). Sextant provides the interface, the shortcuts and textbook-style output.

## In 30 seconds

```console
$ sextant calc "(3+4j)*(2-1j)"
10 + 5j  =  11.180 ∠ 26.57°

$ sextant calc "solve(x^2 - 2*x - 4, x)"
[1 - √5, 1 + √5]
≈ [-1.2361, 3.2361]

$ sextant table water superheated 200 500 100 P=10
Water · Superheated vapor at 10 bar · reference IAPWS
         T        v       u       h        s
        °C    m³/kg   kJ/kg   kJ/kg  kJ/kg·K
sat 179.88  0.19436  2582.7  2777.1    6.585
       200  0.20602  2622.2  2828.3   6.6955
       300  0.25799  2793.6  3051.6   7.1246
       400  0.30661  2957.9  3264.5   7.4669
       500  0.35411    3125  3479.1   7.7641

$ sextant psychro T=30 RH=50
Moist air
T                   30          °C
wet-bulb T          22.001      °C
dew-point T         18.451      °C
RH                  50          %
W                   0.013373    kg/kg d.a.
...
```

And `sextant` on its own opens the full interface.

## Two ways to use it

| | Interface (TUI) | Command line (CLI) |
|---|---|---|
| **How** | `sextant` | `sextant calc "…"`, `solve`, `plot`, `thermo`, `table`, `psychro`, `units` |
| **What for** | work sessions: history, variables, diagrams | an immediate answer, or one to copy into a report |
| **Start-up** | the interface appears instantly; SymPy and CoolProp load in the background | `sextant calc "2+2"` answers in less than 1 s |

`sx` is a short alias of `sextant`.

```console
sextant                              # opens the interface on the Sheet
sextant cycle.sx                     # opens that sheet (or: sextant sheet cycle.sx)
sextant solve cycle.sx               # solves the sheet as a system, without opening the interface
sextant latex cycle.sx               # exports the sheet to LaTeX (cycle.tex)
sextant latex beam.sxe               # draws a structure in LaTeX (beam.tex)
sextant report sheets/               # their values, to cite them in your LaTeX document
sextant thermo                       # opens the interface on Thermodynamics
sextant psychro                      # opens the interface on Psychrometrics
sextant plot "x*y, (x,-1,1), (y,-1,1)" # opens a plot in the viewer
sextant --help                       # help; every command has examples (sextant thermo --help)
```

## Language

Sextant is available in English and Spanish. It uses Spanish if your system is in Spanish and English otherwise. To change it:

| To… | Do this |
|---|---|
| change it for good | `Ctrl+P` → *Language*, then close Sextant and open it again |
| change it for one run | `sextant --lang en` or `sextant --lang es` |
| set it from the environment | the `SEXTANT_LANG` variable: `en` or `es` |

Sheet functions have a name in each language, such as `state` and `estado`, and **both always work**, whichever language is set. A sheet written in one language opens in the other without changes. An English name is a function only in front of a parenthesis, so `air` or `state` can also be variables.

## Example sheets

[`examples/en/`](https://github.com/Dacongan/sextant/tree/main/examples/en) has sheets ready to open with `sextant <file>.sx`:

| Sheet | What it calculates |
|---|---|
| [`rankine.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/rankine.sx) | ideal Rankine cycle written in any order; `Ctrl+R` solves it (or `sextant solve examples/en/rankine.sx`) |
| [`rankine_pressure.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/rankine_pressure.sx) | parametric table: efficiency and turbine exit quality against boiler pressure |
| [`brayton.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/brayton.sx) | air Brayton cycle as an ideal gas with variable cp, with isentropic efficiencies and T-s diagram |
| [`pump_test.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/pump_test.sx) | pump test: efficiency with the uncertainty of each measurement |
| [`ohms_law.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/ohms_law.sx) | Ohm's law with made-up data: columns with ±, table, line and error bars |
| [`air_conditioning.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/air_conditioning.sx) | mixing of outdoor and return air, cooling coil and reheating, with its psychrometric chart |
| [`phasors.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/phasors.sx) | AC circuit with impedances in Ω, currents in A and powers in kW, kVAr and kVA |
| [`hydrostatics.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/hydrostatics.sx) | hydrostatics of a barge from its table of offsets (volume, Δ, KB, BM, KM, TPC) |
| [`stability.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/stability.sx) | GZ curve of a ship at large angles, with its plot, and what happens if GM is negative |
| [`plate_girder.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/plate_girder.sx) | section of a beam made of three plates and its stresses under M and V (made-up data) |
| [`beams.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/beams.sx) | a statically indeterminate beam and the same one with a hinge: diagrams, stresses and deflection (made-up data) |
| [`stresses.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/stresses.sx) | Mohr's circle of a point, the worst point of a short beam and the buckling of a strut (made-up data) |

In [`examples/en/report/`](https://github.com/Dacongan/sextant/tree/main/examples/en/report) there is a lab report in LaTeX, with made-up data, that takes its numbers from a sheet ([how](report.md)).

And circuits, which open the same way and are solved with `Ctrl+R` ([how](circuits.md#solving)):

| Circuit | What it is |
|---|---|
| [`two_meshes.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/en/two_meshes.sxc) | two meshes in DC |
| [`phasors.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/en/phasors.sxc) | an AC circuit, at 50 Hz |
| [`three_phase.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/en/three_phase.sxc) | an unbalanced three-phase star load, with no neutral |
| [`thevenin.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/en/thevenin.sxc) | a load and the Thévenin equivalent of the rest |

And structures, which open the same way and are exported to LaTeX ([how](structures.md)):

| Structure | What it is |
|---|---|
| [`beam.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/en/beam.sxe) | a beam with an overhang, a trapezoidal load, an inclined force and a moment |
| [`frame.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/en/frame.sxe) | a pitched frame with a hinge, wind and a weight |
| [`arch.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/en/arch.sxe) | a three-hinged parabolic arch loaded on one half |

The tests open every one of them, so they always work with the current version.
