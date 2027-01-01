# Roadmap

- [x] **v0.1** Calculation box, complex numbers and phasors, systems of equations, interface with tabs.
- [x] **v0.2** Thermodynamics: 240 fluids, T-s, p-h, P-v and h-s diagrams and Çengel-style tables.
- [x] **v0.3** Psychrometrics: states, processes and psychrometric chart.
- [x] **v0.4** Calculus (antiderivatives, improper integrals, limits) and ODEs: `dsolve` and Euler, improved Euler, RK2 and RK4 with their table of steps; 2D and 3D plots that export to PDF.
- [x] **v0.4.1** Systems of ODEs with explicit Euler, implicit Euler and RK4.
- [x] **v0.4.2** The Sheet: line-by-line calculation with units in brackets and `.sx` files, instead of the Calc box.
- [x] **v0.4.3** Thermo and Psychro diagrams that export to PDF, SVG or PNG for LaTeX, from the Sheet, the tabs and the CLI.
- [x] **v0.5** Matrices with MATLAB syntax (`[2 1 -1; -3 -1 2]`), step-by-step Gauss-Jordan, statistics (normal, t, χ², F, intervals and tests) and least-squares fits with their plot.
- [x] **v0.6** Naval architecture: trapezoidal rule and Simpson with tabulated data, and hydrostatics (waterplane, volume, KB, BM, KM and TPC).
- [x] **v0.7** Systems of equations in the Sheet with `Ctrl+R`, in any order and by blocks, as in EES: initial values, limits, checked units, complex unknowns and thermodynamics inside the equations; `sextant solve sheet.sx`.
- [x] **v0.7.1** Electricity: `[VAr]`, `[F]` as farad, simplified electrical units (`V/Ω` → A) and `conj`, `re`, `im`.
- [x] **v0.8** Interface: three tabs (Sheet, Thermo and Psychro), function menu with `Ctrl+F`, completion with `Tab` and format version in `.sx` files.
- [x] **v0.9** Quality and documentation: tests on Linux, macOS and Windows, phasors with units, README in English, example sheets and validation.
- [x] **v0.10** Naval engineering in 3D (`sextant naval`), parametric tables in the Sheet (`sweep`), matrices with units and more engineering units.
- [x] **v0.11** Materials (metals from MIL-HDBK-5J, Ashby indices and diagrams) and periodic table with orbitals.
- [x] **v0.12** Composites and ceramics, materials catalog with filters (tension, corrosion…) and stress-strain curve; keys for Mac, function search and errors explained in plain words.
- [x] **v0.13** Everything in English and Spanish: interface, command line, function names, data and documentation.
- [x] **v0.14** Woods and high-performance polymers in the materials catalog.
- [x] **v0.15** Interface without tabs: the full-screen Sheet, and the tools in `Ctrl+P`.
- [x] **v0.16** 56 common plastics in the materials catalog.
- [x] **v0.17** Ideal gas with variable cp, with a warning when the real fluid is liquid, and an example Brayton cycle.
- [x] **v1.0** Release on PyPI as `sextant-eng`, `CITATION.cff` and feature freeze.
- [x] **v1.0.1** The Sheet warns before losing changes and keeps a recovery copy.
- [x] **v1.1** Uncertainties in the Sheet (`230 ± 2 [V]`), exporting a sheet to LaTeX and the GZ stability curve at large angles.
- [x] **v1.2** Circuits: editor with 60 elements and circuitikz code, solver in DC and AC with its steps, Thévenin and Norton, and finding a value. A CSV with empty cells no longer mixes rows.
- [x] **v1.3** LaTeX reports that take their numbers from the sheet (`\sx{P}`), data columns with units and uncertainty, fits with their error bars, three-phase loads with power factor correction, direct and inverse Laplace transform and more distributions (binomial, Poisson, exponential and ANOVA). A new default theme, a neutral one.
- [x] **v1.4** Strength of materials: cross-sections (centroid, second moments of area, parallel axis theorem and profiles), statically determinate and indeterminate beams with their diagrams and deflection, and stresses (Mohr's circle, Von Mises, Tresca and buckling).
- [x] **v1.5** 2D structures: an editor where you draw beams, frames and arches with their supports, loads and dimensions, and get the drawing in TikZ and as a PDF, with the sign convention. A straight beam goes to the Sheet, which solves it.
- [ ] **v1.6** Thermodynamic cycles: an editor where you draw the schematic (boiler, turbine, condenser, pump, compressor, valve…), give the data and get the states, the work, the heat and the efficiency, with the steps and in LaTeX.
- [ ] **v1.7** Fluids: pipes and head losses, pumps and their operating point, and forces on surfaces.
- [ ] **v1.8** Ship stability: trim, weights, free surfaces and damage.

The numerical methods taught in class (Euler, RK4, Simpson, Gauss-Jordan…) are programmed by hand on purpose, to show the table of steps, and each one is compared with the reference library, giving the error.

What has changed in each version is in the [CHANGELOG](https://github.com/Dacongan/sextant/blob/main/CHANGELOG.md). From v1.0 on, any change that breaks `.sx` sheets or shortcut names is announced in the CHANGELOG and raises the major version. If you miss something, say so in the [issues](https://github.com/Dacongan/sextant/issues).
