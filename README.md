<h1 align="center">Sextant</h1>

<p align="center">
  <b>Equation solver for the terminal, with units, thermodynamics, beams and circuits, that exports to LaTeX</b>
</p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-33ff66?style=flat-square&labelColor=000000">
  <img alt="MIT license" src="https://img.shields.io/badge/license-MIT-33ff66?style=flat-square&labelColor=000000">
  <img alt="Version 1.5.0" src="https://img.shields.io/badge/version-1.5.0-ffb000?style=flat-square&labelColor=000000">
  <a href="https://github.com/Dacongan/sextant/actions/workflows/tests.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/Dacongan/sextant/tests.yml?branch=main&label=tests&style=flat-square&labelColor=000000"></a>
  <a href="https://dacongan.github.io/sextant/en/"><img alt="Documentation" src="https://img.shields.io/badge/docs-dacongan.github.io-5f6f5f?style=flat-square&labelColor=000000"></a>
  <a href="https://doi.org/10.5281/zenodo.25615117"><img alt="DOI 10.5281/zenodo.25615117" src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25615117-5f6f5f?style=flat-square&labelColor=000000"></a>
</p>

<p align="center"><a href="https://github.com/Dacongan/sextant/blob/main/README.es.md">Leer en español</a></p>

<p align="center">
  <img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/demo.gif" alt="Demo: an ideal Rankine cycle written in any order in the Sheet, solved with Ctrl+R, then its T-s diagram opened in the viewer and exported to ts.pdf" width="100%">
</p>

Sextant is a calculator for engineering work in the terminal: quick lookups (the enthalpy of steam at 10 bar and 300 °C, the water condensed in a cooling coil) and heavier calculations (a system of equations with thermodynamic properties inside). The maths is done by established libraries (SymPy, NumPy/SciPy, CoolProp, Pint); Sextant provides the interface, the shortcuts and textbook-style output.

## Why Sextant

Sextant's Sheet works like an [EES](https://fchartsoftware.com/ees/) equation window: you write equations with units in any order and it solves them as a system. The table lists what each program has and what it lacks.

| | Sextant | EES |
|---|:---:|:---:|
| Equations in any order, solved by blocks | Yes | Yes |
| Unit checking of each equation | Yes | Yes |
| Real-fluid properties (steam, refrigerants) | Yes (CoolProp, 240 fluids) | Yes |
| Property functions beyond real fluids and moist air (ideal gas, incompressibles, solids) | Partial (ideal gas) | Yes |
| Moist-air properties and processes | Yes | Yes |
| Complex unknowns (AC circuits) | Yes | Yes |
| Parametric tables | Yes (one variable, `sweep`) | Yes |
| Uncertainty propagation | Yes (`230 ± 2 [V]`) | Yes |
| Optimization | No | Yes |
| Arrays and `Duplicate` loops | Partial (matrices, no `Duplicate`) | Yes |
| Diagram window (schematic with inputs and results) | Partial (circuits only) | Yes |
| Free | Yes | No |
| Open source | Yes (MIT) | No |
| Native on macOS and Linux | Yes | No |
| Plain-text files that work with git | Yes (`.sx`, UTF-8) | No |
| Runs in a terminal (also over SSH) | Yes | No |
| Vector plot export for LaTeX (PDF, SVG) | Yes | Partial |

## Quick start

You need **Python 3.11 or later** and [pipx](https://pipx.pypa.io). Nothing needs compiling: every dependency, CoolProp included, ships as a prebuilt wheel. The package is called `sextant-eng` because `sextant` on PyPI is a different program; the command is still `sextant`. Tests run on Linux, macOS and Windows.

```console
pipx install sextant-eng
```

```console
$ sextant calc "(3+4j)*(2-1j)"
10 + 5j  =  11.180 ∠ 26.57°

$ sextant thermo water P=10bar T=300C
Water · superheated vapor · reference IAPWS
         value  unit
T          300  °C
P           10  bar
h       3051.6  kJ/kg
s       7.1246  kJ/kg·K
...
```

| Command | What it does |
|---|---|
| `sextant` (or `sx`) | opens the interface on the Sheet; `Ctrl+P` opens the tools |
| `sextant cycle.sx` | opens a sheet |
| `sextant solve cycle.sx` | solves a sheet without opening the interface |
| `sextant latex cycle.sx` | exports a sheet to LaTeX: formulas, results and plots |
| `sextant report sheets/` | the values, tables and plots of your sheets, to cite them in LaTeX with `\sx{P}` |
| `sextant thermo`, `sextant psychro` | open the Thermodynamics or Psychrometrics screen |
| `sextant circuits` | circuit editor: draw it with the mouse or the keyboard, solve it (DC and AC) and take it to LaTeX as `circuitikz` code |
| `sextant structures` | structure editor: beams, frames and arches with their loads and dimensions, which come out as TikZ and as a PDF |
| `sextant materials` | materials catalog: alloys, composites, ceramics, woods and polymers, with filters, their source, Ashby charts and stress-strain curve |
| `sextant materials 7075-T6` | the data of one material |
| `sextant elements` | periodic table, 18 or 32 columns |
| `sextant naval` | naval architecture screen: shaded 3D hull with K, B, G and M, hydrostatics and stability |
| `sextant units "250 MPa" ksi` | converts units |
| `sextant --help` | help; every command has examples (`sextant thermo --help`) |

In the interface, **Ctrl+R** solves the sheet, **Ctrl+F** opens the function menu (each function with a form and a live preview), **Ctrl+G** opens the plot on the current line, **Ctrl+L** exports the sheet to LaTeX and **Ctrl+S** saves.

Sextant works in **English and Spanish**. It follows the language of your system; to change it, use `Ctrl+P` → *Language* or `sextant --lang en`. Functions have a name in each language (`state` and `estado`) and both always work, so sheets can be shared.

## Gallery

<table>
  <tr>
    <td width="50%"><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/sheet.svg" alt="The Sheet: lines of a steam turbine and an AC circuit, each result on the right and the full table of the current line below"></td>
    <td width="50%"><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/systems.svg" alt="Sheet solved with Ctrl+R: a turbine written out of order and two complex mesh currents, with the solution table, the blocks and the residuals"></td>
  </tr>
  <tr>
    <td><b>Sheet.</b> Each line is evaluated as you type, with units in brackets (<code>P1 = 10 [bar]</code>). Below, the full result of the current line.</td>
    <td><b>Solver.</b> Ctrl+R solves the whole sheet as a system, in any order and by blocks, with complex unknowns and property calls inside the equations.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/thermo.svg" alt="Thermodynamics: water saturation dome on a T-s diagram, three numbered states and the property table"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/psychro.svg" alt="Psychrometrics: psychrometric chart with relative-humidity and enthalpy lines, four states joined by processes and the balance of the last process"></td>
  </tr>
  <tr>
    <td><b>Thermodynamics.</b> Any two properties of any CoolProp fluid, the state on T-s, p-h, P-v or h-s diagrams, and saturation tables in f, g and fg columns.</td>
    <td><b>Psychrometrics.</b> Moist-air states and processes on the psychrometric chart, with sensible, latent and total heat per kg of dry air.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/materials.svg" alt="Materials catalog with 7075 aluminum selected: list by family, data with their source, Ashby chart and stress-strain curve"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/periodic-table.svg" alt="Periodic table with iron selected, its properties and its last orbital"></td>
  </tr>
  <tr>
    <td><b>Materials.</b> About a hundred aerospace alloys, 39 composites, 52 ceramics, 194 woods and 70 polymers, each value with its source, with filters (strength, seawater corrosion…), Ashby charts, rankings and an approximate stress-strain curve.</td>
    <td><b>Periodic table.</b> The 118 elements, in 18 or 32 columns, with their properties and their orbitals in 3D.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/beam.svg" alt="Diagrams of an 8-metre beam fixed on the left and supported on the right: shear force, bending moment with positive values downwards and deflected shape, with the value written at each important point"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/mohr.svg" alt="Mohr's circle of a point with its principal stresses and its maximum shear stress; beside it, the element with the given stresses and the same one turned 15.48 degrees, with the principal ones"></td>
  </tr>
  <tr>
    <td><b>Beams.</b> Statically determinate and indeterminate, with hinges: reactions, diagrams, stresses, slopes and deflection, with their steps. The section, from pieces or from your own profiles, with its parallel axis table.</td>
    <td><b>Stresses and buckling.</b> Mohr's circle, Von Mises and Tresca at a point, the worst point of a beam, and buckling with Euler, Johnson-Ostenfeld and Eurocode 3.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/structures.svg" alt="Structure editor: a pitched frame with a hinge, wind on a column, a load on the rafter, a weight and its dimensions; on the right, the palette of elements and the properties of the chosen load"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/structures-pdf.svg" alt="The same frame in the PDF, with its supports, loads and dimensions, the axes of each bar and a legend with the sign convention"></td>
  </tr>
  <tr>
    <td><b>Structure editor.</b> Beams, frames and arches, with the mouse or the keyboard (<code>sextant structures</code>). One key takes a straight beam to the Sheet, where it is solved.</td>
    <td><b>In LaTeX.</b> The drawing comes out as TikZ, with dimensions and texts placed without overlapping and the sign convention in a legend. It does not calculate frames or arches: it draws them.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/circuits.svg" alt="Circuit editor: a voltage source, a current source and three resistors, one of them turned 30 degrees, with their names, values and polarities; on the right, the palette of elements and the properties of the chosen one"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/circuit-results.svg" alt="Results of the same circuit: on the left, the voltage of each element on the drawing; on the right, the node voltages and the voltage, current and power of each element"></td>
  </tr>
  <tr>
    <td><b>Circuit editor.</b> 60 elements, with the mouse or the keyboard. It comes out as circuitikz code, ready for LaTeX (<code>sextant circuits</code>).</td>
    <td><b>Results.</b> Ctrl+R solves it in DC or AC, with the steps, the power balance and the Thévenin and Norton equivalents. From there, to the Sheet or to LaTeX.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/report.svg" alt="First page of the example report: Ohm's law with a coil, with a table of readings, each with its uncertainty, the equation of the fit and the resistance, 10.0 ± 0.1 ohms. The data are made up"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/en/screenshots/report-plot.svg" alt="The figure of the same report: voltage and current with their error bars and the fitted line"></td>
  </tr>
  <tr>
    <td><b>Reports in LaTeX.</b> Numbers, tables and plots come from your sheet: you write <code>\sx{R}</code> and the value appears with its ± and its unit. This is the <a href="https://github.com/Dacongan/sextant/tree/main/examples/en/report">example report</a>, with made-up data.</td>
    <td><b>If the data change</b>, <code>sextant report sheets/</code> exports them again and the document follows. A name that does not exist gives an error when compiling, never a gap.</td>
  </tr>
</table>

## Example: an ideal Rankine cycle

[`examples/en/rankine.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/rankine.sx) is the sheet from the demo. The equations come before the data, in no particular order; text in double quotes is a comment. `state('Water', P=…, s=…)` is a water state from two properties, and `s3.h` its enthalpy.

```
"Ideal Rankine cycle, written in any order: Ctrl+R solves it"
eta = W_net/Q_in [%]
W_net = m*((s3.h - s4.h) - (s2.h - s1.h))
Q_in = m*(s3.h - s2.h) [MW]
s4 = state('Water', P=P_low, s=s3.s)
s2 = state('Water', P=P_high, s=s1.s)
s3 = state('Water', P=P_high, T=T_max)
s1 = state('Water', P=P_low, x=0)
"Data"
W_net = 50 [MW]
P_high = 30 [bar]
T_max = 350 [C]
P_low = 0.1 [bar]
"Results"
m [kg/s]
s4.x
diagram(s1, s2, s3, s4)
```

`sextant solve examples/en/rankine.sx` gives the thermal efficiency, the heat input, the steam mass flow and the turbine exit quality (the list of blocks is left out here):

```
Solution of examples/en/rankine.sx
variable  value
η         33.443 %
Wnet      50 MW
Qin       149.51 MW
m         51.179 kg/s
s3        Water · superheated vapor · reference IAPWS …
s4        Water · saturated mixture · reference IAPWS …
s2        Water · compressed liquid · reference IAPWS …
s1        Water · saturated liquid · reference IAPWS …
Plow      0.1 bar
Phigh     30 bar
Tmax      350 °C

Other lines:
   15  m [kg/s]  →  51.179 kg/s
   16  s4.x  →  0.81281
   17  diagram(s1, s2, s3, s4)  →  ▸ 2D plot
...
11 unknowns in 11 blocks · maximum residual 1.4e-16 (line 3)
```

More sheets in [`examples/en/`](https://github.com/Dacongan/sextant/tree/main/examples/en): the same cycle with a parametric table over the boiler pressure ([`rankine_pressure.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/rankine_pressure.sx)), an air Brayton cycle as an ideal gas ([`brayton.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/brayton.sx)), an air-conditioning process with its psychrometric chart ([`air_conditioning.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/air_conditioning.sx)), an AC circuit with phasors in Ω, A and kVA ([`phasors.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/phasors.sx)), the hydrostatics of a barge from its table of offsets ([`hydrostatics.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/hydrostatics.sx)), the GZ curve of a ship at large angles ([`stability.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/stability.sx)), the stresses in a plate girder, with its section ([`plate_girder.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/plate_girder.sx)), a statically indeterminate beam with its diagrams ([`beams.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/beams.sx)), Mohr's circle and the buckling of a strut ([`stresses.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/stresses.sx)), the test of a pump with the uncertainty of each measurement ([`pump_test.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/pump_test.sx)) and Ohm's law from made-up readings, with its table, its error bars and its line ([`ohms_law.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/ohms_law.sx)). There are circuits too: two meshes in DC ([`two_meshes.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/en/two_meshes.sxc)), one in AC ([`phasors.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/en/phasors.sxc)), an unbalanced three-phase load ([`three_phase.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/en/three_phase.sxc)) and a Thévenin equivalent ([`thevenin.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/en/thevenin.sxc)). The tests open every file.

## Checked against NIST

The tests compare the results with the [NIST Chemistry WebBook](https://webbook.nist.gov/chemistry/fluid/), which is public. Each value comes from the query linked in its row (24 December 2026):

| Property | State | NIST | Sextant | Relative error | URL |
|---|---|---|---|---|---|
| Water: h | 10 bar, 300 °C | 3051.6324 kJ/kg | 3051.6324 kJ/kg | < 0.00001 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=10&TLow=200&THigh=300&TInc=100&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Water: saturation T | 10 bar | 179.87801 °C | 179.87801 °C | < 0.00001 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatT&Digits=8&PLow=10&PHigh=10&PInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Water: saturation P | 100 °C | 101.41800 kPa | 101.41800 kPa | < 0.00001 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatP&Digits=8&TLow=100&THigh=100&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Water: h | 50 bar, 20 °C | 88.606939 kJ/kg | 88.606939 kJ/kg | < 0.00001 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=50&TLow=20&THigh=20&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| R134a: h of the saturated vapor | −10 °C, ASHRAE reference | 244.52054 kJ/kg | 244.52087 kJ/kg | 0.00013 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C811972&Type=SatP&Digits=8&TLow=-10&THigh=-10&TInc=1&RefState=ASH&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| N₂, ideal gas: h | 300 K, 100 Pa | 311.41709 kJ/kg | 311.41731 kJ/kg | 0.00007 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7727379&Type=IsoBar&Digits=8&P=0.001&TLow=26.85&THigh=726.85&TInc=700&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| N₂, ideal gas: h | 1000 K, 100 Pa | 1075.6541 kJ/kg | 1075.6541 kJ/kg | < 0.00001 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7727379&Type=IsoBar&Digits=8&P=0.001&TLow=26.85&THigh=726.85&TInc=700&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |

- The nearly exact matches are expected: CoolProp and NIST use the same reference formulations (IAPWS-95 for water), so the table checks that Sextant uses CoolProp correctly (units, references, inputs), not the physics.
- The NIST WebBook does not include air or humid air. The ideal gas is checked with N₂, comparing `ideal_gas` with the NIST real gas at 100 Pa, where the two agree; air uses the CoolProp model.
- Psychrometrics is checked with mass and energy balances in the tests.
- For refrigerants, enthalpy depends on the reference state: NIST is asked for the same one Sextant uses, ASHRAE.

## Documentation

The full reference is at **[dacongan.github.io/sextant/en](https://dacongan.github.io/sextant/en/)**: every function by category, thermodynamics, psychrometrics, units, the keyboard and how the code is organized.

- [Contributing](https://github.com/Dacongan/sextant/blob/main/CONTRIBUTING.md): how to add a module.
- **Citing:** use the DOI [10.5281/zenodo.25615117](https://doi.org/10.5281/zenodo.25615117), which always leads to the latest version, or [`CITATION.cff`](https://github.com/Dacongan/sextant/blob/main/CITATION.cff) (GitHub shows it as “Cite this repository”).
- **License:** [MIT](https://github.com/Dacongan/sextant/blob/main/LICENSE). Made by David Conesa Pagán ([@Dacongan](https://github.com/Dacongan)). Thermodynamic properties by [CoolProp](http://www.coolprop.org) (Bell et al., 2014, *Ind. Eng. Chem. Res.* 53(6), 2498–2508).
