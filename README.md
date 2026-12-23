<h1 align="center">Sextant</h1>

<p align="center">
  <b>An engineering calculator for the terminal.</b><br>
  Equation solving, thermodynamics, psychrometrics, phasors and numerical methods, with units,<br>
  in a text-based interface or a single command.
</p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-33ff66?style=flat-square&labelColor=000000">
  <img alt="MIT license" src="https://img.shields.io/badge/license-MIT-33ff66?style=flat-square&labelColor=000000">
  <img alt="Version 0.11.0" src="https://img.shields.io/badge/version-0.11.0-ffb000?style=flat-square&labelColor=000000">
  <a href="https://github.com/Dacongan/sextant/actions/workflows/tests.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/Dacongan/sextant/tests.yml?branch=main&label=tests&style=flat-square&labelColor=000000"></a>
  <a href="https://dacongan.github.io/sextant/"><img alt="Documentation" src="https://img.shields.io/badge/docs-dacongan.github.io-5f6f5f?style=flat-square&labelColor=000000"></a>
</p>

<p align="center"><a href="https://github.com/Dacongan/sextant/blob/main/README.es.md">Leer en español</a></p>

> **UI currently in Spanish; English UI planned for v1.1.** Function names such as `estado`, `aire` or `diagrama` are Spanish too. This README and the [example](#example-an-ideal-rankine-cycle) explain what each one does.

<p align="center">
  <img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/demo.gif" alt="Demo: an ideal Rankine cycle written in any order in the Sheet tab, solved with Ctrl+R, then its T-s diagram opened in the viewer and exported to ts.pdf" width="100%">
</p>

Sextant is a calculator for engineering work in the terminal: quick lookups (the enthalpy of steam at 10 bar and 300 °C, the water condensed in a cooling coil) and heavier calculations (a system of equations with thermodynamic properties inside). The maths is done by established libraries (SymPy, NumPy/SciPy, CoolProp, Pint); Sextant provides the interface, the shortcuts and textbook-style output.

## Why Sextant

Sextant's Sheet works like an [EES](https://fchartsoftware.com/ees/) equation window: you write equations with units in any order and it solves them as a system. The table lists what each program has and what it lacks.

| | Sextant | EES |
|---|:---:|:---:|
| Equations in any order, solved by blocks | Yes | Yes |
| Unit checking of each equation | Yes | Yes |
| Real-fluid properties (steam, refrigerants) | Yes (CoolProp, 240 fluids) | Yes |
| Property functions beyond real fluids and moist air (ideal gas, incompressibles, solids) | No | Yes |
| Moist-air properties and processes | Yes | Yes |
| Complex unknowns (AC circuits) | Yes | Yes |
| Parametric tables | Yes (one variable, `barrido`) | Yes |
| Optimization | No | Yes |
| Uncertainty propagation | No | Yes |
| Arrays and `Duplicate` loops | Partial (matrices, no `Duplicate`) | Yes |
| Diagram window (schematic with inputs and results) | No | Yes |
| Free | Yes | No |
| Open source | Yes (MIT) | No |
| Native on macOS and Linux | Yes | No |
| Plain-text files that work with git | Yes (`.sx`, UTF-8) | No |
| Runs in a terminal (also over SSH) | Yes | No |
| Vector plot export for LaTeX (PDF, SVG) | Yes | Partial |

## Quick start

You need **Python 3.11 or later** and [pipx](https://pipx.pypa.io). Nothing needs compiling: every dependency, CoolProp included, ships as a prebuilt wheel. Tests run on Linux, macOS and Windows.

```console
pipx install git+https://github.com/Dacongan/sextant
```

```console
$ sextant calc "(3+4j)*(2-1j)"
10 + 5j  =  11.180 ∠ 26.57°

$ sextant thermo water P=10bar T=300C
Water · vapor sobrecalentado · referencia IAPWS
         valor  unidad
T          300  °C
P           10  bar
h       3051.6  kJ/kg
s       7.1246  kJ/kg·K
...
```

| Command | What it does |
|---|---|
| `sextant` (or `sx`) | opens the interface on the Sheet tab |
| `sextant cycle.sx` | opens a sheet |
| `sextant solve cycle.sx` | solves a sheet without opening the interface |
| `sextant thermo`, `sextant psychro` | open the Termo or Psicro tab |
| `sextant materials` | materials catalogue: alloys, composites and ceramics, with filters, their source, Ashby charts and stress-strain curve |
| `sextant materials 7075-T6` | the data of one material |
| `sextant elements` | periodic table, 18 or 32 columns |
| `sextant naval` | naval architecture screen: shaded 3D hull with K, B, G and M, hydrostatics and stability |
| `sextant units "250 MPa" ksi` | converts units |
| `sextant --help` | help; every command has examples (`sextant thermo --help`) |

In the interface, **Ctrl+R** solves the sheet, **Ctrl+F** opens the function menu (each function with a form and a live preview), **Ctrl+G** opens the plot on the current line and **Ctrl+S** saves.

## Gallery

<table>
  <tr>
    <td width="50%"><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/hoja.svg" alt="Sheet tab: lines of a steam turbine and an AC circuit, each result on the right and the full table of the current line below"></td>
    <td width="50%"><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/sistemas.svg" alt="Sheet solved with Ctrl+R: a turbine written out of order and two complex mesh currents, with the solution table, the blocks and the residuals"></td>
  </tr>
  <tr>
    <td><b>Sheet.</b> Each line is evaluated as you type, with units in brackets (<code>P1 = 10 [bar]</code>). Below, the full result of the current line.</td>
    <td><b>Solver.</b> Ctrl+R solves the whole sheet as a system, in any order and by blocks, with complex unknowns and property calls inside the equations.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/termo.svg" alt="Termo tab: water saturation dome on a T-s diagram, three numbered states and the property table"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/psicro.svg" alt="Psicro tab: psychrometric chart with relative-humidity and enthalpy lines, four states joined by processes and the balance of the last process"></td>
  </tr>
  <tr>
    <td><b>Termo.</b> Any two properties of any CoolProp fluid, the state on T-s, p-h, P-v or h-s diagrams, and saturation tables in f, g and fg columns.</td>
    <td><b>Psicro.</b> Moist-air states and processes on the psychrometric chart, with sensible, latent and total heat per kg of dry air.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/materiales.svg" alt="Materials catalogue with 7075 aluminium selected: list by family, data with their source, Ashby chart and stress-strain curve"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/tabla-periodica.svg" alt="Periodic table with iron selected, its properties and its last orbital"></td>
  </tr>
  <tr>
    <td><b>Materials.</b> About a hundred aerospace alloys, 39 composites and 52 ceramics, each value with its source, with filters (strength, sea water corrosion…), Ashby charts, rankings and an approximate stress-strain curve.</td>
    <td><b>Periodic table.</b> The 118 elements, in 18 or 32 columns, with their properties and their orbitals in 3D.</td>
  </tr>
</table>

## Example: an ideal Rankine cycle

[`examples/rankine.sx`](https://github.com/Dacongan/sextant/blob/main/examples/rankine.sx) is the sheet from the demo. The equations come before the data, in no particular order; text in double quotes is a comment. `estado('Water', P=…, s=…)` is a water state from two properties, and `e3.h` its enthalpy.

```
"Ciclo Rankine ideal, escrito en cualquier orden: Ctrl+R lo resuelve"
eta = W_neto/Q_in [%]
W_neto = m*((e3.h - e4.h) - (e2.h - e1.h))
Q_in = m*(e3.h - e2.h) [MW]
e4 = estado('Water', P=P_baja, s=e3.s)
e2 = estado('Water', P=P_alta, s=e1.s)
e3 = estado('Water', P=P_alta, T=T_max)
e1 = estado('Water', P=P_baja, x=0)
"Datos"
W_neto = 50 [MW]
P_alta = 30 [bar]
T_max = 350 [C]
P_baja = 0.1 [bar]
"Resultados"
m [kg/s]
e4.x
diagrama(e1, e2, e3, e4)
```

`sextant solve examples/rankine.sx` gives the thermal efficiency, the heat input, the steam mass flow and the turbine exit quality (the list of blocks is left out here):

```
Solución de examples/rankine.sx
variable  valor
eta       33.443 %
W_neto    50 MW
Q_in      149.51 MW
m         51.179 kg/s
e3        Water · vapor sobrecalentado · referencia IAPWS …
e4        Water · mezcla saturada · referencia IAPWS …
e2        Water · líquido comprimido · referencia IAPWS …
e1        Water · líquido saturado · referencia IAPWS …
P_baja    0.1 bar
P_alta    30 bar
T_max     350 °C

Otras líneas:
   15  m [kg/s]  →  51.179 kg/s
   16  e4.x  →  0.81281
   17  diagrama(e1, e2, e3, e4)  →  ▸ gráfica 2D
...
11 incógnitas en 11 bloques · residuo máximo 9.9e-16 (línea 3)
```

More sheets in [`examples/`](https://github.com/Dacongan/sextant/tree/main/examples): the same cycle with a parametric table over the boiler pressure ([`rankine_presion.sx`](https://github.com/Dacongan/sextant/blob/main/examples/rankine_presion.sx)), an air-conditioning process with its psychrometric chart ([`climatizacion.sx`](https://github.com/Dacongan/sextant/blob/main/examples/climatizacion.sx)), an AC circuit with phasors in Ω, A and kVA ([`fasores.sx`](https://github.com/Dacongan/sextant/blob/main/examples/fasores.sx)) and the hydrostatics of a barge from its table of offsets ([`hidrostatica.sx`](https://github.com/Dacongan/sextant/blob/main/examples/hidrostatica.sx)). The tests open every one of them.

## Validation against Çengel

The tests compare results with tables and solved examples from Çengel and Boles, *Termodinámica*. Some of them:

| Check | Edition | Page | Sextant | Book |
|---|---|---|---|---|
| Water at 1 MPa and 300 °C: h (Table A-6) |  |  | 3051.6 kJ/kg | 3051.6 kJ/kg |
| Saturated water at 10 bar: T (A-5) |  |  | 179.88 °C | 179.88 °C |
| Saturated water at 100 °C: P (A-4) |  |  | 101.42 kPa | 101.42 kPa |
| Water at 5 MPa and 20 °C: h (A-7) |  |  | 88.61 kJ/kg | 88.61 kJ/kg |
| Saturated R134a at −10 °C: hg (A-11) |  |  | 244.52 kJ/kg | 244.51 kJ/kg |
| Cooling coil, ex. 14-8: condensed water |  |  | 0.131 kg/min | 0.131 kg/min |
| Cooling coil, ex. 14-8: heat removed |  |  | 512 kJ/min | 511 kJ/min |
| Mixing of airstreams, ex. 14-10: T and RH |  |  | 18.9 °C, 89 % | 19.0 °C, 89 % |

The small differences in psychrometrics come from Çengel treating air as an ideal gas, while CoolProp uses a real-gas model.

## Documentation

The full reference is at **[dacongan.github.io/sextant](https://dacongan.github.io/sextant/)** (in Spanish for now, like the interface): every function by category, thermodynamics, psychrometrics, units, the keyboard and how the code is organised.

- [Contributing](https://github.com/Dacongan/sextant/blob/main/CONTRIBUTING.md): how to add a module.
- **Citing:** a `CITATION.cff` file with a Zenodo DOI will come with v1.0. Until then, please cite the repository URL.
- **License:** [MIT](https://github.com/Dacongan/sextant/blob/main/LICENSE). Made by David Conesa Pagán ([@Dacongan](https://github.com/Dacongan)). Thermodynamic properties by [CoolProp](http://www.coolprop.org) (Bell et al., 2014, *Ind. Eng. Chem. Res.* 53(6), 2498–2508).
