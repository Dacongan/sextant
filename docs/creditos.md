# Créditos y licencia

Sextant se apoya en:

- [Textual](https://textual.textualize.io) y [textual-plotext](https://github.com/Textualize/textual-plotext) para la interfaz.
- [Typer](https://typer.tiangolo.com) y [Rich](https://rich.readthedocs.io) para la línea de comandos.
- [SymPy](https://www.sympy.org) y [NumPy](https://numpy.org) para el cálculo.
- [CoolProp](http://www.coolprop.org) para las propiedades termodinámicas. Bell, I. H., Wronski, J., Quoilin, S. y Lemort, V. (2014). *Pure and Pseudo-pure Fluid Thermophysical Property Evaluation and the Open-Source Thermophysical Property Library CoolProp*. Industrial & Engineering Chemistry Research, 53(6), 2498–2508.
- [Pint](https://pint.readthedocs.io) para las unidades.

Datos:

- **Metales:** U.S. Department of Defense, *Metallic Materials and Elements for Aerospace Vehicle Structures*, MIL-HDBK-5J, 2003 (difusión pública sin límite).
- **Elementos:** masas atómicas de la [CIAAW](https://www.ciaaw.org) (IUPAC), energías de ionización de la [NIST Atomic Spectra Database](https://physics.nist.gov/asd) y lo demás de [PubChem](https://pubchem.ncbi.nlm.nih.gov/periodic-table/) (NIH).
- **Compuestos:** U.S. Department of Defense, *Composite Materials Handbook, Volume 2. Polymer Matrix Composites Materials Properties*, MIL-HDBK-17-2F, 2002 (difusión pública sin límite).
- **Curva de tensión-deformación:** Ramberg, W. y Osgood, W. R., *Description of Stress-Strain Curves by Three Parameters*, NACA TN-902, 1943.
- **Cerámicas:** National Institute of Standards and Technology, NISTIR 6853 (2002), NISTIR 6153 (1998) y J. Res. NIST 105, 709 (2000); NASA/TM-2002-211821 y NASA/TM-2000-210026.
- **Maderas:** Forest Products Laboratory, U.S. Department of Agriculture, *Wood Handbook. Wood as an Engineering Material*, FPL-GTR-190, 2010.
- **Plásticos comunes:** U.S. Department of Defense, *Military Standardization Handbook: Plastics*, MIL-HDBK-700A, 1975.
- **Polímeros de altas prestaciones:** N. J. Johnston y P. M. Hergenrother, *High Performance Thermoplastics: A Review of Neat Resin and Composite Properties*, NASA TM-89104, 1987.

- **Corrosión:** S. C. Dexter, *Handbook of Oceanographic Engineering Materials, Volume I*, WHOI-4-72, 1972; NASA, MSFC-STD-3029 Rev. A, 2005; U.S. Army Corps of Engineers, REMR Technical Note EM-CR-1.5, 1988.

- **Índices de selección:** Ashby, M. F., *Materials Selection in Mechanical Design*, 6.ª ed.
- **Criterios de estabilidad:** Organización Marítima Internacional, *International Code on Intact Stability, 2008*, [resolución MSC.267(85)](<https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.267(85).pdf>), parte A, 2.2.

Los valores de comprobación salen del [NIST Chemistry WebBook](https://webbook.nist.gov/chemistry/fluid/), NIST Standard Reference Database Number 69. La consulta de cada uno está en [Comprobado frente al NIST](validacion.md).

## Cómo citar Sextant

> Conesa Pagán, D. (2026). *Sextant* [Software]. Zenodo. [https://doi.org/10.5281/zenodo.25615117](https://doi.org/10.5281/zenodo.25615117)

Ese DOI lleva siempre a la última versión. Indica también la versión que usaste (`sextant --version`). Los mismos datos están en [`CITATION.cff`](https://github.com/Dacongan/sextant/blob/main/CITATION.cff), y GitHub los da en formato APA y BibTeX con el botón «Cite this repository».

## Licencia

**Licencia MIT.** Hecho por David Conesa Pagán ([@Dacongan](https://github.com/Dacongan)).
