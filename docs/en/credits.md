# Credits and license

Sextant relies on:

- [Textual](https://textual.textualize.io) and [textual-plotext](https://github.com/Textualize/textual-plotext) for the interface.
- [Typer](https://typer.tiangolo.com) and [Rich](https://rich.readthedocs.io) for the command line.
- [SymPy](https://www.sympy.org) and [NumPy](https://numpy.org) for the calculations.
- [CoolProp](http://www.coolprop.org) for thermodynamic properties. Bell, I. H., Wronski, J., Quoilin, S. and Lemort, V. (2014). *Pure and Pseudo-pure Fluid Thermophysical Property Evaluation and the Open-Source Thermophysical Property Library CoolProp*. Industrial & Engineering Chemistry Research, 53(6), 2498–2508.
- [Pint](https://pint.readthedocs.io) for units.

Data:

- **Metals:** U.S. Department of Defense, *Metallic Materials and Elements for Aerospace Vehicle Structures*, MIL-HDBK-5J, 2003 (unlimited public release).
- **Elements:** atomic masses from [CIAAW](https://www.ciaaw.org) (IUPAC), ionization energies from the [NIST Atomic Spectra Database](https://physics.nist.gov/asd) and everything else from [PubChem](https://pubchem.ncbi.nlm.nih.gov/periodic-table/) (NIH).
- **Composites:** U.S. Department of Defense, *Composite Materials Handbook, Volume 2. Polymer Matrix Composites Materials Properties*, MIL-HDBK-17-2F, 2002 (unlimited public release).
- **Stress-strain curve:** Ramberg, W. and Osgood, W. R., *Description of Stress-Strain Curves by Three Parameters*, NACA TN-902, 1943.
- **Ceramics:** National Institute of Standards and Technology, NISTIR 6853 (2002), NISTIR 6153 (1998) and J. Res. NIST 105, 709 (2000); NASA/TM-2002-211821 and NASA/TM-2000-210026.
- **Woods:** Forest Products Laboratory, U.S. Department of Agriculture, *Wood Handbook. Wood as an Engineering Material*, FPL-GTR-190, 2010.
- **Common plastics:** U.S. Department of Defense, *Military Standardization Handbook: Plastics*, MIL-HDBK-700A, 1975.
- **High-performance polymers:** N. J. Johnston and P. M. Hergenrother, *High Performance Thermoplastics: A Review of Neat Resin and Composite Properties*, NASA TM-89104, 1987.
- **Corrosion:** S. C. Dexter, *Handbook of Oceanographic Engineering Materials, Volume I*, WHOI-4-72, 1972; NASA, MSFC-STD-3029 Rev. A, 2005; U.S. Army Corps of Engineers, REMR Technical Note EM-CR-1.5, 1988.
- **Selection indices:** Ashby, M. F., *Materials Selection in Mechanical Design*, 6th ed.
- **Stability criteria:** International Maritime Organization, *International Code on Intact Stability, 2008*, [resolution MSC.267(85)](<https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.267(85).pdf>), part A, 2.2.

The check values come from the [NIST Chemistry WebBook](https://webbook.nist.gov/chemistry/fluid/), NIST Standard Reference Database Number 69. The query for each one is in [Checked against NIST](validation.md).

## Citing Sextant

> Conesa Pagán, D. (2026). *Sextant* [Computer software]. Zenodo. [https://doi.org/10.5281/zenodo.25615117](https://doi.org/10.5281/zenodo.25615117)

That DOI always leads to the latest version. Please also state the version you used (`sextant --version`). The same data are in [`CITATION.cff`](https://github.com/Dacongan/sextant/blob/main/CITATION.cff), and GitHub gives them in APA and BibTeX format with the “Cite this repository” button.

## License

**MIT license.** Made by David Conesa Pagán ([@Dacongan](https://github.com/Dacongan)).
