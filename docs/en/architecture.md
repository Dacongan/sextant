# How it works inside

```mermaid
flowchart TB
    U(["You"]) --> CLI["<b>cli.py</b><br/>sextant calc · solve · thermo · table · psychro · units · plot"]
    U --> TUI["<b>tui/</b><br/>the Sheet, Ctrl+F menu, plot viewer<br/>and Ctrl+P tools"]
    TUI --> SH["<b>sheet.py · solver.py</b><br/>line-by-line Sheet and systems of equations"]
    CLI --> SH
    SH --> EV["<b>evaluator.py</b><br/>expressions, with a closed list of functions"]
    CLI --> EV
    CLI --> FMT["<b>format.py</b><br/>how each result is shown"]
    TUI --> FMT
    EV --> MOD
    TUI --> MOD
    subgraph MOD["modules/ · pure functions, no print and no interface"]
        PH["phasors"]
        SY["systems"]
        CA["calculus"]
        OD["odes"]
        ST["stats"]
        NA["naval"]
        TH["thermo"]
        PS["psychro"]
        MA["materials"]
        EL["elements"]
        PL["plot"]
        UN["units"]
    end
    PH --> L1[("cmath")]
    SY --> L2[("SymPy · NumPy · SciPy")]
    CA --> L2
    OD --> L2
    ST --> L2
    NA --> CA
    TH --> L3[("CoolProp")]
    PS --> L3
    MA --> L6[("data/*.csv")]
    EL --> L6
    PL --> L5[("matplotlib, when exporting")]
    UN --> L4[("Pint")]
```

The ideas behind the code:

1. **The maths is not programmed by hand.** It is done by libraries tested over many years: SymPy (symbolic), NumPy (numerical), CoolProp (thermodynamic properties) and Pint (units). Sextant is the interface layer, the shortcuts and the format.
2. **Calculation and presentation are separate.** Each module in `modules/` is a file of pure functions: they receive data and return results. The interface and the command line call those same functions, so each calculation is written only once.
3. **One module, one category.** Each module declares its category (`CATEGORY`, and `CATEGORY_ORDER` for its position) and its functions are used from the Sheet. The `Ctrl+F` menu generates its forms on its own, from the signature and description of each function. The `Ctrl+P` tools (Thermodynamics, Psychrometrics, Materials, Periodic table and Naval engineering) also have a screen of their own, registered in `TOOLS`, in `tui/app.py`.
4. **Fast start.** SymPy, CoolProp and Pint are imported the first time they are needed, not on opening. The interface preloads them in the background while you start typing. Tests check that a simple calculation does not load SymPy and that importing the modules does not load CoolProp or Pint.
5. **Only the terminal and only Python.** No browser or windows, and nothing to compile. The only exception is the PDF preview of a circuit or a structure, and only on request.
6. **Two languages, one source.** In the code, each text the user sees is written in Spanish inside `tr(...)`, and its English version is in `english.py`. A test fails if one is missing. The data files are translated when they are read, without touching their figures.

```
src/sextant/
├── cli.py              command line (Typer)
├── evaluator.py        expressions: fast or symbolic mode and shortcuts
├── names.py            English names of the functions
├── sheet.py            Sheet: lines, units in brackets, dependencies and .sx files
├── menu.py             function menu (Ctrl+F) and Tab completion
├── solver.py           solves the equations of the Sheet: one unknown and systems by blocks
├── sweep.py            parametric tables
├── uncertainty.py      uncertainties: V = 230 ± 2 [V]
├── columns.py          columns of data: calculations row by row
├── csv_columns.py      columns of a CSV, with the unit and the ± of their headers
├── latex.py            the sheet in LaTeX: sextant latex and Ctrl+L
├── report.py           a folder of sheets, to cite their values: sextant report
├── report_tex.py       and its LaTeX commands: \sx, \sxtable...
├── circuits.py         circuits: model, connections and circuitikz code
├── circuit_shapes.py   circuits: symbols drawn the same way on the screen and on paper
├── circuit_edit.py     circuits: moving, rotating, duplicating... without disconnecting anything
├── circuit_connections.py  and the check that it was so
├── circuit_file.py     circuits: .sxc files
├── circuit_solver.py   circuits: the solver, by modified nodal analysis
├── circuit_thevenin.py circuits: Thévenin and Norton equivalents
├── circuit_unknown.py  circuits: finding a value written as ?
├── circuit_report.py   circuits: results and steps as text
├── circuit_report_latex.py  and in LaTeX
├── circuit_sheet.py    circuits: their data and equations, to the Sheet
├── structures.py       plane structures: model, scale, dimensions and checks
├── structure_shapes.py structures: the strokes of each element on the screen
├── structure_edit.py   structures: moving, rotating, stretching... with what each bar carries
├── structure_layout.py structures: where everything goes on the paper, with nothing overlapping
├── structure_latex.py  structures: loose TikZ or with the macros of data/sextant_estructuras.sty
├── structure_file.py   structures: .sxe files
├── structure_sheet.py  structures: a straight beam, written in the Sheet as beam(...)
├── preview.py          PDF preview of a circuit or a structure
├── format.py           output: complex numbers in polar form, tables, units
├── i18n.py             language: tr(...) and which language to use
├── english.py          the texts in English
├── data_english.py     the texts of the data files in English
├── tui/                interface (Textual): app, theme, Sheet, plot viewer and tools
└── modules/
    ├── phasors.py      complex numbers and phasors
    ├── three_phase.py  three-phase star and delta loads, and capacitors
    ├── systems.py      systems of equations
    ├── thermo.py       states, saturation, dome and tables (CoolProp)
    ├── psychro.py      moist air, processes and chart (CoolProp)
    ├── calculus.py     antiderivatives, integrals, limits; trapezoidal rule and Simpson
    ├── odes.py         ODEs: dsolve, Euler, Heun, midpoint and RK4
    ├── laplace.py      Laplace transform and its inverse, with steps
    ├── plot.py         2D and 3D plots; export to PDF, SVG and PNG
    ├── stats.py        distributions, intervals, tests and fits (SciPy)
    ├── materials.py    metals, composites, ceramics, woods and polymers, filters, Ashby indices and diagrams
    ├── elements.py     periodic table
    ├── naval.py        hydrostatics from tabulated data (Simpson and trapezoidal), initial stability and GZ curve
    ├── sections.py     sections: centroid, second moments, Steiner, section moduli and Q
    ├── beams.py        beams: reactions, N, V, M, stresses, slopes and deflection, with SymPy's Beam
    ├── stresses.py     stresses at a point: Mohr's circle, Von Mises, Tresca and the worst point of a beam
    ├── buckling.py     buckling: Euler, Johnson-Ostenfeld and Eurocode 3
    └── units.py        units (Pint)
```

## Development

```console
git clone https://github.com/Dacongan/sextant
cd sextant
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

- **Screenshots:** `python docs/capturas.py` opens the real app and saves each screen in `docs/capturas/`; with `--lang en`, in English in `docs/en/screenshots/`.
- **Animated demo:** `vhs docs/en/demo.tape` (it needs [VHS](https://github.com/charmbracelet/vhs) and ttyd: `brew install vhs ttyd`; they are not Sextant dependencies). The Spanish one is `docs/demo.tape`.
- **This documentation:** `mkdocs serve -f mkdocs.en.yml` opens it locally and `mkdocs build --strict -f mkdocs.en.yml` checks the links; without `-f`, the Spanish one. It is published on GitHub Pages when changes in `docs/` reach `main`. The styles and the KaTeX start-up code, which draws the formulas, are in `web/assets/`, shared by both languages.
- **Sheet blocks on the website:** <code>```sx</code> follows the previous ones on its page, <code>```sx-sheet</code> is a separate sheet and <code>```sx-solve</code> is solved with Ctrl+R. The result goes after `//`, and `tests/test_web.py` checks that it is the one you get.
- **Adding a module:** see [CONTRIBUTING.md](https://github.com/Dacongan/sextant/blob/main/CONTRIBUTING.md).
