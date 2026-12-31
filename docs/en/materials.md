# Materials and periodic table

## Materials

Sextant has the properties of about a hundred alloys (steels, stainless steels, aluminum, magnesium, titanium, superalloys, beryllium, copper and cobalt-nickel), of 39 composite materials, nearly all of carbon fiber, of 52 ceramics, of 194 woods and of 70 polymers: 56 common plastics and 14 high-performance ones. Counting each temper separately, that is 651 materials. **Every result says where it comes from**, with the table and the page, so that you can cite it.

### Catalog

`sextant materials`, or "Materials" in `Ctrl+P`, opens the catalog. On the left are the materials by family; on the right, the data sheet of the chosen one with its source, its place on the Ashby diagram and its stress-strain curve.

<img src="screenshots/materials.svg" alt="Materials catalog with 7075 aluminum chosen: the list by family, the data sheet with its source, the E-rho diagram and the stress-strain curve" width="100%">

The search box takes a name (`7075`), a family (`titanium`) or a filter (`rho<3000 and Sy>400`). `Ctrl+F` opens the filter panel, which writes it for you.

| Key | What it does |
|---|---|
| `↑` `↓` | change material |
| `Tab` / `Shift+Tab` | change variant: form, thickness, basis and direction, temperature and moisture in composites, or origin and moisture in woods |
| `Enter` | send it to the Sheet: `m1 = material('7075 T6', …)`. On a family, opens or closes it |
| `Ctrl+F` | filter panel |
| `Ctrl+T` | change diagram: E-ρ, Su-ρ, Su-E and, if they do not fit at once, the curve or the data sheet |
| `Ctrl+G` | enlarge the diagram; there, `e` exports it to PDF, SVG or PNG |
| `Ctrl+Y` | enlarge the stress-strain curve |
| `Ctrl+N` | the rest of the data sheet, if it does not fit |
| `Esc` | go back |

With 140 columns or more you see both drawings at once.

### Choosing a material: the filters

`Ctrl+F` is where you fill in what the material has to meet, and the panel keeps count of how many do:

<img src="screenshots/filters.svg" alt="Filter panel: tension it must withstand, safety factor, resistance to seawater and salt water, and minimum and maximum of each property" width="100%">

- **Tension it must withstand**, with its safety factor. It is compared with the yield strength `Sy` in metals and high-performance polymers, and with the tensile strength `Su` in composites and common plastics, which have no `Sy`. Ceramics and woods are left out, because their data are in flexure.
- **Seawater, salt water and fresh water** (see "Corrosion").
- **Family** and a minimum and a maximum for each property.

`Enter` applies the filters and the Ashby diagram marks those that meet them. The panel leaves its text in the search box (`sea>=3 and St>=300 and rho<=5000`), which works just the same in `find_material(where='…')`, in `ranking` and in `sextant materials --where "…"`.

**A material without the data does not pass the filter**, and Sextant says how many are in that case: they may be suitable, but it cannot be checked. There are no filters for price, weldability, recycling or carbon footprint, because we have no open source with those data.

### Corrosion

| Name | What it rates | Values | Source |
|---|---|---|---|
| `sea` | general corrosion in seawater | from 0 (very poor) to 5 (inert) | S. C. Dexter, *Handbook of Oceanographic Engineering Materials, Vol. I*, WHOI-4-72, 1972, pp. 11-12 |
| `scc` | stress corrosion cracking in salt water | 1 (low), 2 (medium) or 3 (high) | NASA, MSFC-STD-3029 Rev. A, 2005, tables I to III |
| `fresh` | corrosion in fresh water (rivers and reservoirs) | from 0 (very poor) to 5 (inert) | U.S. Army Corps of Engineers, REMR TN EM-CR-1.5, 1988 |

- **`sea` and `scc` are not the same.** A 4130 steel does not crack easily in salt water (`scc` 3), but it rusts (`sea` 1). For a loaded part under water you have to look at both.
- **Each rating applies only to the alloys named by its source**, with their temper and form. The others show "—".
- **There are very few data for fresh water:** the 300 series stainless steels, 17-4PH H1150, Custom 450 and carbon steel. The note does not give a scale: the rating is our reading of what it says, and the data sheet explains it. That an alloy resists seawater does not guarantee that it resists fresh water, and we have found no open data for aluminum.
- **They are a guideline.** The result also depends on the oxygen, speed and temperature of the water and on the metals in contact.

### Commands and functions

| In the terminal | In the Sheet | What it does |
|---|---|---|
| `sextant materials` | | opens the catalog |
| `sextant materials 7075-T651 --t 10mm` | `material('7075-T651', t=10 [mm])` | data sheet of the material |
| | `find_material('17-4PH')` | lists all the tempers of an alloy |
| `sextant materials --where "rho<3000 and Sy>400"` | `find_material(where='rho<3000 and Sy>400')` | filters |
| `sextant materials --index "E^0.5/rho" --top 5` | `ranking('E^0.5/rho', top=5)` | sorts by an Ashby index |
| `sextant materials --diagram E-rho --index "E^0.5/rho"` | `ashby('E-rho', 'E^0.5/rho')` | Ashby diagram (in the Sheet, `Ctrl+G`) |
| `sextant materials 7075-T6 --bibtex` | `reference('7075-T6', bibtex=True)` | reference for the bibliography |
| | `indices()` | the most common indices |
| `sextant materials AS4/3501-6 --direction 2` | `material('AS4/3501-6', direction=2)` | a composite, in the transverse direction |
| `sextant materials T650-35/976 --temp 121 --wet` | `material('T650-35/976', temp=121 [C], wet=True)` | hot and wet |
| `sextant materials "Sitka spruce" --wet` | `material('Sitka spruce', form='Canada', wet=True)` | a green wood; in the Sheet, also by its origin |
| `sextant materials 7075-T651 --curve` | `stress_strain('7075-T651')` | stress-strain curve |

In the Sheet, properties have their units and are used like any other variable:

```text
m = material('7075-T651', t=10 [mm])
F = 20 [kN]
A = (F / m.Sy) [mm^2]
```

**Properties:** `E` and `G` in GPa; `Sy` (yield strength), `Su` (ultimate strength), `Sc` (compressive yield strength) and `Ss` (ultimate shear strength) in MPa; `rho` in kg/m³; `nu`; `el` (elongation) in %; in composites, woods and common plastics, `Scu` (ultimate compressive strength) in MPa; in composites, also `ILSS` (interlaminar shear strength) in MPa, and `temp` (test temperature) in °C; in ceramics, `KIC` (fracture toughness) in MPa·m½; `St` (what it withstands in tension) in MPa; `sea`, `scc` and `fresh` (corrosion); `t_min` and `t_max` (thickness) in mm. Filters also take texts, in quotes: `family=='Titanium'`, `basis=='A'`, `direction=='L'`. The words work in English and Spanish: `family=='Titanio'` finds the same.

<img src="screenshots/ashby.svg" alt="Ashby diagram of Young's modulus against density, by family, with the line of the index" width="100%">

### Stress-strain curve

**It is a calculated curve, not a tested one.** It is for seeing the shape and comparing; not for calculating with it in the plastic range.

- **Metals:** the Ramberg-Osgood equation, ε = σ/E + 0.002·(σ/Sy)ⁿ, with the exponent n that makes the plastic strain at fracture (Su) equal to the elongation in the handbook. That elongation includes necking, so the curve is only approximate near fracture (W. Ramberg and W. R. Osgood, NACA TN-902, 1943).
- **If the elongation is missing** in that direction, the one from another direction of the same product is used and the title says so. If there is none, only the elastic range is drawn.
- **Composites and ceramics:** a straight line to fracture. For ceramics, in flexure.
- **High-performance polymers:** only the elastic range, because the source gives no more points.
- **Common plastics:** there is no curve, because the source does not give the yield strength.
- **Woods:** there is no curve. In flexure they stop being linear before breaking and the handbook does not give that part.

### What the values are: metals

They come from **MIL-HDBK-5J** (*Metallic Materials and Elements for Aerospace Vehicle Structures*, U.S. Department of Defense, 31 January 2003), approved for unlimited public release. Before you use them, bear in mind:

- **They are design minimums, not typical values.** A manufacturer's data sheet usually gives higher numbers. The **A** basis is exceeded by 99 % of the population and the **B** basis by 90 %, both with 95 % confidence; **S** is the specification minimum.
- **The handbook is no longer in force:** MMPDS replaces it. It is good for studying, comparing and preliminary sizing, not for certification.
- One alloy has many variants (form, thickness, basis and grain direction: L, LT or ST). The data sheet shows **the one with the lowest yield strength** and how many there are; you narrow it down with `form`, `t`, `basis` and `direction`. The ranking takes the least favorable variant of each material.
- A value the handbook does not give shows as "—". It is not filled in from another source.

### What the values are: composites

They come from **MIL-HDBK-17-2F** (*Composite Materials Handbook, Volume 2. Polymer Matrix Composites Materials Properties*, U.S. Department of Defense, 17 June 2002), approved for unlimited public release. Before you use them, bear in mind:

- **They are tests of a lamina, not of a laminate.** The data sheet gives direction 1 (that of the fiber or, in a fabric, of the warp), at room temperature and without moisture. Direction 2 is the transverse one and performs much worse. The ranking and the diagrams use direction 1: a real laminate, with plies in several directions, performs worse.
- **They are means of the tests, not design minimums.** Only 10 of the 39 also have a **B** basis (`basis='B'`). When they are compared with metals, the ranking warns that it mixes types of value.
- **Many come from few specimens** (*Screening* class). The data sheet says how many there are behind each value, which table it comes from and which fiber volume it is normalized to.
- **They have no yield strength** (`Sy`): they break without yielding. Indices and filters with `Sy` do not include them; use `Su`.
- Three materials have no density, because the handbook only gives a range, and they are left out of the indices with `rho`.
- **The handbook is no longer in force:** CMH-17 follows it. It is not valid for certification.

### What the values are: ceramics

They come from five public reports by NIST and NASA, and each data sheet cites its own:

| Source | What it gives |
|---|---|
| R. G. Munro, *Elastic Moduli Data for Polycrystalline Oxide Ceramics*, NISTIR 6853, 2002 | `E`, `G`, `nu` and theoretical density of 24 oxides |
| R. G. Munro, S. W. Freiman and T. L. Baker, *Fracture Toughness Data for Brittle Materials*, NISTIR 6153, 1998 | `KIC` of 24 ceramics and, for most of them, `E` and density |
| R. G. Munro, *Material Properties of Titanium Diboride*, J. Res. NIST 105, 2000 | titanium diboride |
| NASA/TM-2002-211821 and NASA/TM-2000-210026 | silicon nitrides AS800, SN282 and NC-132 |

- **They are typical values, not design minimums.** They change a lot with porosity, grain size and process.
- **`Su` is the flexural strength**, not the tensile one. Only four ceramics have it.
- **The oxides of NISTIR 6853 are pore-free material at 23 °C**, calculated with the fit of the report itself. `G` and `nu` come from `E` and the bulk modulus. When the report estimates some coefficient, the data sheet says so.
- **They have no yield strength or elongation:** they break without yielding.
- You find them by formula, grade or name: `material('Al2O3')`, `material('NC-132')`, `material('silicon nitride AS800')`.

### What the values are: woods

They come from the ***Wood Handbook*** (Forest Products Laboratory, U.S. Department of Agriculture, FPL-GTR-190, 2010), tables 5–3a (United States), 5–4a (Canada) and 5–5a (imported):

- **They are means of small specimens without knots or defects.** A real beam takes considerably less: it is designed with the tables of its strength class, not with these data.
- **The data sheet gives dry wood**, at 12 % moisture, in the direction of the grain. With `wet=True` you get it green, freshly cut. Direction 2 is perpendicular to the grain and takes much less. For some imported woods the test is at 15 % moisture, and the data sheet says so.
- **`Su` is the flexural strength.** In direction 2, the tensile one. `Scu` is the ultimate compressive strength parallel to the grain and `Sc`, the compression perpendicular to it up to the proportional limit. There is no `Sy`.
- **`E` is measured in flexure** and is not corrected for shear deflection: according to the handbook, with that correction it rises by 10 %.
- **The density is calculated.** The handbook gives the specific gravity and Sextant applies its equations 4–11 and 4–12. The data sheet says from which value. It is not given for green wood, because it depends on the water in it.
- You find them by the name in the handbook: `material('White oak')`, `material('Sitka spruce', form='Canada')`. Many also have their Spanish name.

### What the values are: high-performance polymers

They are 14 high-performance thermoplastics (PEEK, PPS, PEI, PSU, PES, polyimides…), unreinforced and at 25 °C. They come from N. J. Johnston and P. M. Hergenrother, *High Performance Thermoplastics: A Review of Neat Resin and Composite Properties*, NASA TM-89104, 1987, table IV.

- **They are typical values, taken mostly from product literature**, as the report itself says. They change with the grade, the process, the temperature and the loading rate.
- **They have no density**, because the report does not give it: they are left out of the indices and diagrams with `rho`. They are in the others, such as `Sy/E`.
- The data sheet also gives the glass transition temperature (Tg) and warns when `E` is in flexure or when the elongation is "more than" stated.

### What the values are: common plastics

They are 56 plastics (PE, PP, PVC, PS, ABS, PC, PMMA, POM, PTFE, nylon, epoxy, polyester…), with and without glass fiber. They come from **MIL-HDBK-700A** (*Military Standardization Handbook: Plastics*, U.S. Department of Defense, 17 March 1975), table II. Before you use them, bear in mind:

- **They are for comparing and shortlisting, not for calculating.** The handbook is from 1975 and does not say where its values come from. To size a part, use the manufacturer's data sheet.
- **The handbook gives ranges, and the value is the midpoint**, calculated by Sextant. The data sheet also shows the range: PP has `E` = 1.33 GPa (1.1–1.55). A wide range means that the value changes a lot from one grade to another.
- **`Su` is the tensile strength**, which can be at yield or at break: the handbook does not tell them apart. There is no `Sy`, so indices and filters with `Sy` leave them out; use `Su`.
- **Nylon absorbs water and loses stiffness.** Where the handbook tells them apart, the data sheet gives the dry values and adds in the notes those at 50 % relative humidity: the modulus of nylon 6 drops from 2.72 to 0.965 GPa.
- **Those on page 61 are missing**, because it cannot be read in the scan: other acrylics, the allyls and butadiene-styrene. A single value that cannot be read well or that looks like a misprint has been left empty, and the data sheet says so.
- You can find them by their abbreviation or their name: `material('PP')`, `material('HDPE')`, `material('nylon 6')`. You get the basic, unreinforced grade; `find_material('PP')` lists them all.

### How they were checked

**Metals.** The data are extracted from the PDF by a program (`tools/extraer_mil_hdbk_5j.py`), not by hand. The rows have been compared with another PDF reader and with the previous edition (MIL-HDBK-5H, 1998). The differences have been reviewed one by one: they are corrections in 5J or cells that span several columns. A sample has also been checked against manufacturers' data sheets.

Columns that are inconsistent in the handbook itself (for example, an A basis higher than the B one), tables without a statistical basis and fiber laminates have been left out.

**Composites.** They are also extracted by a program (`tools/extraer_mil_hdbk_17_2f.py`). The 1337 means compared with another PDF reader match, and so do 807 of the 814 compared with the previous edition (MIL-HDBK-17-2E, 1999); the other 7 are from tests not collected here or from a column that 2E splits in two. Two elongations of HITEX 33 6k/E7K8 have been left empty, because in the handbook itself they do not match its modulus and strength.

**Ceramics and corrosion.** The NIST reports and the Woods Hole one are scans: their tables were copied by looking at the page (`tools/ceramicas.py` and `tools/corrosion.py`) and those of ceramics were checked against an OCR. The NIST SRD databases, which are copyrighted, are not used.

**Woods.** They are extracted by a program (`tools/extraer_wood_handbook.py`). The handbook gives each table twice, in metric and in inch-pound units, and the 2459 values have been compared: 8 do not match each other, and their data sheet says so. In table 5–3 the inch-pound value is used, which is the original one according to the handbook; in 5–4 there is no way to know which one is right and it is left empty.

**High-performance polymers.** The report is a scan and its table was copied by looking at the page (`tools/polimeros.py`).

**Common plastics.** The handbook is also a scan and was copied by looking at each page (`tools/plasticos.py`). Of 267 values compared with an OCR, 249 match; the other 18 were reviewed by enlarging the page. In addition, 80 of the 89 compared with a CERN report (MPS/Int. CO 66-25, 1966) are compatible with it. The clearest difference is the modulus of POM homopolymer: 5.2 × 10⁵ psi in the handbook and 1.78 × 10⁵ psi in the CERN one. The handbook value has been kept.

### Your own materials

Save CSV files in `~/.config/sextant/materials/`. The columns have the names of the properties, and `alloy` and `source` are required:

```text
alloy,family,E,rho,Sy,Su,kind,source
PLA,Polymer,3.5,1240,,50,typical,"Manufacturer's data sheet, 2025"
```

If a ranking mixes design minimums with other types of value (`kind`), it warns you. The numbers in this example are made up.

## Periodic table

`sextant elements`, or "Periodic table" in `Ctrl+P`, opens the 118 elements with their properties: mass, group, electron configuration, oxidation states, electronegativity, radius, ionization, affinity, melting point, boiling point and density.

<img src="screenshots/periodic-table.svg" alt="Periodic table with iron chosen, its properties and its last orbital" width="100%">

| Key | What it does |
|---|---|
| arrows or mouse | choose an element |
| typing a symbol | go to it: `f` `e` → Fe |
| `space` | switch between the standard table (18 columns) and the long one (32), with lanthanides and actinides in place |
| `Tab` | see its orbitals in 3D |
| `Enter` | send it to the Sheet: `el_Fe1 = element('Fe')` |
| `Ctrl+N` | the rest of the data, if the terminal is short |
| `Esc` | go back |

`sextant elements Fe` gives the data without opening the screen. In the Sheet, `element('Fe').mass` is the atomic mass with its unit.

### Orbitals

`Tab` opens the orbitals of the chosen element, rotating in 3D. On the right are the subshells in filling order, with their electrons (↑↓).

<img src="screenshots/orbitals.svg" alt="3d z² orbital of iron in 3D and, on the right, its subshells with the electrons" width="100%">

| Key | What it does |
|---|---|
| `↑` `↓` | change subshell: 4s, 3d… |
| `←` `→` | change orbital within it: 3d z², 3d xz… |
| `space` | stop or keep rotating |
| `Tab` or `Esc` | go back to the table |

Each dot is a possible position of the electron, drawn at random according to |ψ|²: where there are more dots, it is more likely to be found. The two colors, with + and −, are the sign of ψ.

**It is an approximation:** they are hydrogen-like orbitals, the exact solution for a single electron, with the effective charge from Slater's rules. In an atom with more electrons, the shape is a good guide, but the size is approximate. The electrons of each subshell are placed with Hund's rule.

### Sources

In the long table, group 3 is Sc, Y, Lu and Lr. **Sources:** masses, IUPAC/CIAAW; ionization energies, NIST; everything else, PubChem. PubChem values that another database does not confirm are left empty.
