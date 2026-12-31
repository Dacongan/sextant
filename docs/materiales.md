# Materiales y tabla periódica

## Materiales

Sextant trae las propiedades de unas cien aleaciones (aceros, aceros inoxidables, aluminio, magnesio, titanio, superaleaciones, berilio, cobre y cobalto-níquel), de 39 materiales compuestos, casi todos de fibra de carbono, de 52 cerámicas, de 194 maderas y de 70 polímeros: 56 plásticos comunes y 14 de altas prestaciones. Contando cada tratamiento por separado, son 651 materiales. **Cada resultado dice de dónde sale**, con la tabla y la página, para poder citarlo.

### Catálogo

`sextant materials`, o «Materiales» en `Ctrl+P`, abre el catálogo. A la izquierda están los materiales por familias; a la derecha, la ficha del elegido con su fuente, su sitio en el diagrama de Ashby y su curva de tensión-deformación.

<img src="capturas/materiales.svg" alt="Catálogo de materiales con el aluminio 7075 elegido: la lista por familias, la ficha con su fuente, el diagrama E-rho y la curva de tensión-deformación" width="100%">

El buscador admite un nombre (`7075`), una familia (`titanio`) o un filtro (`rho<3000 and Sy>400`). `Ctrl+F` abre el panel de filtros, que lo escribe por ti.

| Tecla | Qué hace |
|---|---|
| `↑` `↓` | cambiar de material |
| `Tab` / `Shift+Tab` | cambiar de variante: forma, espesor, base y dirección, temperatura y humedad en los compuestos, u origen y humedad en las maderas |
| `Enter` | enviarlo a la Hoja: `m1 = material('7075 T6', …)`. Sobre una familia, la abre o la cierra |
| `Ctrl+F` | panel de filtros |
| `Ctrl+T` | cambiar de diagrama: E-ρ, Su-ρ, Su-E y, si no cabe a la vez, la curva o la ficha |
| `Ctrl+G` | ampliar el diagrama; allí, `e` lo exporta a PDF, SVG o PNG |
| `Ctrl+Y` | ampliar la curva de tensión-deformación |
| `Ctrl+N` | el resto de la ficha, si no cabe entera |
| `Esc` | volver |

Con 140 columnas o más se ven los dos dibujos a la vez.

### Elegir un material: los filtros

Con `Ctrl+F` se rellena lo que se le pide al material y el panel va contando cuántos lo cumplen:

<img src="capturas/filtros.svg" alt="Panel de filtros: tracción que debe aguantar, coeficiente de seguridad, resistencia al agua de mar y salada, y mínimo y máximo de cada propiedad" width="100%">

- **Tracción que debe aguantar**, con su coeficiente de seguridad. Se compara con el límite elástico `Sy` en los metales y los polímeros de altas prestaciones, y con la resistencia a tracción `Su` en los compuestos y los plásticos comunes, que no tienen `Sy`. Las cerámicas y las maderas no entran, porque sus datos son a flexión.
- **Agua de mar, agua salada y agua dulce** (ver «Corrosión»).
- **Familia** y un mínimo y un máximo para cada propiedad.

`Enter` aplica los filtros y el diagrama de Ashby marca los que cumplen. El panel deja su texto en el buscador (`sea>=3 and St>=300 and rho<=5000`), que sirve igual en `buscar_material(where='…')`, en `ranking` y en `sextant materials --where "…"`.

**Un material sin el dato no cumple el filtro**, y se dice cuántos hay así: puede que valgan, pero no se puede comprobar. No hay filtros de precio, soldabilidad, reciclaje ni huella de carbono, porque no tenemos una fuente abierta con esos datos.

### Corrosión

| Nombre | Qué valora | Valores | Fuente |
|---|---|---|---|
| `sea` | corrosión general en agua de mar | de 0 (muy mala) a 5 (inerte) | S. C. Dexter, *Handbook of Oceanographic Engineering Materials, Vol. I*, WHOI-4-72, 1972, págs. 11-12 |
| `scc` | agrietamiento bajo tensión en agua salada | 1 (baja), 2 (media) o 3 (alta) | NASA, MSFC-STD-3029 Rev. A, 2005, tablas I a III |
| `fresh` | corrosión en agua dulce (ríos y embalses) | de 0 (muy mala) a 5 (inerte) | U.S. Army Corps of Engineers, REMR TN EM-CR-1.5, 1988 |

- **`sea` y `scc` no son lo mismo.** Un acero 4130 no se agrieta con facilidad en agua salada (`scc` 3), pero se oxida (`sea` 1). Para una pieza sumergida y cargada hay que mirar las dos.
- **Cada valoración se aplica solo a las aleaciones que nombra su fuente**, con su tratamiento y su forma. Las demás salen con «—».
- **En agua dulce hay muy pocos datos:** los inoxidables de la serie 300, el 17-4PH H1150, el Custom 450 y el acero al carbono. La nota no da una escala: la valoración es nuestra lectura de lo que dice, y la ficha lo explica. Que una aleación resista el agua de mar no garantiza que resista la dulce, y del aluminio no hemos encontrado datos abiertos.
- **Son orientativas.** El resultado depende también del oxígeno, la velocidad y la temperatura del agua y de los metales en contacto.

### Órdenes y funciones

| En la terminal | En la Hoja | Qué hace |
|---|---|---|
| `sextant materials` | | abre el catálogo |
| `sextant materials 7075-T651 --t 10mm` | `material('7075-T651', t=10 [mm])` | ficha del material |
| | `buscar_material('17-4PH')` | lista todos los tratamientos de una aleación |
| `sextant materials --where "rho<3000 and Sy>400"` | `buscar_material(where='rho<3000 and Sy>400')` | filtra |
| `sextant materials --index "E^0.5/rho" --top 5` | `ranking('E^0.5/rho', top=5)` | ordena por un índice de Ashby |
| `sextant materials --diagram E-rho --index "E^0.5/rho"` | `ashby('E-rho', 'E^0.5/rho')` | diagrama de Ashby (en la Hoja, `Ctrl+G`) |
| `sextant materials 7075-T6 --bibtex` | `referencia('7075-T6', bibtex=True)` | referencia para la bibliografía |
| | `indices()` | los índices más habituales |
| `sextant materials AS4/3501-6 --direction 2` | `material('AS4/3501-6', direction=2)` | un compuesto, en la dirección transversal |
| `sextant materials T650-35/976 --temp 121 --wet` | `material('T650-35/976', temp=121 [C], wet=True)` | en caliente y con humedad |
| `sextant materials "Sitka spruce" --wet` | `material('Sitka spruce', form='Canadá', wet=True)` | una madera en verde; en la Hoja, también por su origen |
| `sextant materials 7075-T651 --curve` | `tension_deformacion('7075-T651')` | curva de tensión-deformación |

En la Hoja, las propiedades llevan sus unidades y se usan como cualquier variable:

```text
m = material('7075-T651', t=10 [mm])
F = 20 [kN]
A = (F / m.Sy) [mm^2]
```

**Propiedades:** `E` y `G` en GPa; `Sy` (límite elástico), `Su` (rotura), `Sc` (límite elástico a compresión) y `Ss` (rotura a cortante) en MPa; `rho` en kg/m³; `nu`; `el` (alargamiento) en %; en los compuestos, las maderas y los plásticos comunes, `Scu` (rotura a compresión) en MPa; en los compuestos, también `ILSS` (cortante interlaminar) en MPa, y `temp` (temperatura del ensayo) en °C; en las cerámicas, `KIC` (tenacidad a la fractura) en MPa·m½; `St` (lo que aguanta a tracción) en MPa; `sea`, `scc` y `fresh` (corrosión); `t_min` y `t_max` (espesor) en mm. En los filtros valen también los textos, entre comillas: `family=='Titanio'`, `basis=='A'`, `direction=='L'`.

<img src="capturas/ashby.svg" alt="Diagrama de Ashby del módulo de Young frente a la densidad, por familias, con la recta del índice" width="100%">

### Curva de tensión-deformación

**Es una curva calculada, no ensayada.** Sirve para ver la forma y comparar; no para calcular con ella en la zona plástica.

- **Metales:** la ecuación de Ramberg-Osgood, ε = σ/E + 0.002·(σ/Sy)ⁿ, con el exponente n que hace que en la rotura (Su) la deformación plástica sea el alargamiento del manual. Ese alargamiento incluye la estricción, así que la curva es solo aproximada cerca de la rotura (W. Ramberg y W. R. Osgood, NACA TN-902, 1943).
- **Si falta el alargamiento** en esa dirección, se toma el de otra dirección de la misma pieza y el título lo dice. Si no hay ninguno, solo se dibuja el tramo elástico.
- **Compuestos y cerámicas:** una recta hasta la rotura. En las cerámicas, a flexión.
- **Polímeros de altas prestaciones:** solo el tramo elástico, porque la fuente no da más puntos.
- **Plásticos comunes:** no hay curva, porque la fuente no da el límite elástico.
- **Maderas:** no hay curva. A flexión dejan de ser lineales antes de romperse y el manual no da ese tramo.

### Qué valores son: metales

Salen del **MIL-HDBK-5J** (*Metallic Materials and Elements for Aerospace Vehicle Structures*, U.S. Department of Defense, 31 de enero de 2003), de difusión pública sin límite. Antes de usarlos, ten en cuenta:

- **Son mínimos de diseño, no valores típicos.** Una hoja de fabricante suele dar números más altos. La base **A** la supera el 99 % de la población y la **B**, el 90 %, las dos con un 95 % de confianza; la **S** es el mínimo de la especificación.
- **El manual ya no está en vigor:** lo sustituye el MMPDS. Sirve para estudiar, comparar y predimensionar, no para certificar.
- Una misma aleación tiene muchas variantes (forma, espesor, base y dirección del grano: L, LT o ST). La ficha enseña **la de menor límite elástico** y cuántas hay; se acota con `form`, `t`, `basis` y `direction`. El ranking toma de cada material su variante más desfavorable.
- Un dato que el manual no da sale como «—». No se rellena con otra fuente.

### Qué valores son: compuestos

Salen del **MIL-HDBK-17-2F** (*Composite Materials Handbook, Volume 2. Polymer Matrix Composites Materials Properties*, U.S. Department of Defense, 17 de junio de 2002), de difusión pública sin límite. Antes de usarlos, ten en cuenta:

- **Son ensayos de una lámina, no de un laminado.** La ficha da la dirección 1 (la de la fibra o, en un tejido, la de la urdimbre), a temperatura ambiente y sin humedad. La dirección 2 es la transversal y rinde mucho menos. El ranking y los diagramas usan la dirección 1: un laminado real, con capas en varias direcciones, rinde menos.
- **Son medias de los ensayos, no mínimos de diseño.** Solo 10 de los 39 tienen también base **B** (`basis='B'`). Al compararlos con metales, el ranking avisa de que mezcla tipos de valor.
- **Muchos son de pocas probetas** (clase *Screening*). La ficha dice cuántas hay detrás de cada dato, de qué tabla sale y a qué volumen de fibra está normalizado.
- **No tienen límite elástico** (`Sy`): se rompen sin fluir. Los índices y filtros con `Sy` no los incluyen; usa `Su`.
- Tres materiales no tienen densidad, porque el manual solo da un intervalo, y no entran en los índices con `rho`.
- **El manual ya no está en vigor:** le sigue el CMH-17. No vale para certificar.

### Qué valores son: cerámicas

Salen de cinco informes públicos del NIST y de la NASA, y la ficha cita el suyo:

| Fuente | Qué da |
|---|---|
| R. G. Munro, *Elastic Moduli Data for Polycrystalline Oxide Ceramics*, NISTIR 6853, 2002 | `E`, `G`, `nu` y densidad teórica de 24 óxidos |
| R. G. Munro, S. W. Freiman y T. L. Baker, *Fracture Toughness Data for Brittle Materials*, NISTIR 6153, 1998 | `KIC` de 24 cerámicas y, de la mayoría, `E` y densidad |
| R. G. Munro, *Material Properties of Titanium Diboride*, J. Res. NIST 105, 2000 | diboruro de titanio |
| NASA/TM-2002-211821 y NASA/TM-2000-210026 | nitruros de silicio AS800, SN282 y NC-132 |

- **Son valores típicos, no mínimos de diseño.** Cambian mucho con la porosidad, el tamaño de grano y el proceso.
- **`Su` es la resistencia a flexión**, no a tracción. Solo cuatro cerámicas la tienen.
- **Los óxidos del NISTIR 6853 son material sin poros a 23 °C**, calculado con el ajuste del propio informe. `G` y `nu` salen de `E` y del módulo volumétrico. Cuando el informe estima algún coeficiente, la ficha lo dice.
- **No tienen límite elástico ni alargamiento:** se rompen sin fluir.
- Se encuentran por su fórmula, su grado o su nombre: `material('Al2O3')`, `material('NC-132')`, `material('nitruro de silicio AS800')`.

### Qué valores son: maderas

Salen del ***Wood Handbook*** (Forest Products Laboratory, U.S. Department of Agriculture, FPL-GTR-190, 2010), tablas 5–3a (Estados Unidos), 5–4a (Canadá) y 5–5a (importadas):

- **Son medias de probetas pequeñas, sin nudos ni defectos.** Una viga real aguanta bastante menos: se calcula con las tablas de su clase resistente, no con estos datos.
- **La ficha da la madera seca**, al 12 % de humedad, y en la dirección de la fibra. Con `wet=True` sale en verde, recién cortada. La dirección 2 es la perpendicular a la fibra y aguanta mucho menos. En algunas maderas importadas el ensayo es al 15 % de humedad, y la ficha lo dice.
- **`Su` es la resistencia a flexión.** En la dirección 2, a tracción. `Scu` es la rotura a compresión paralela a la fibra y `Sc`, la compresión perpendicular hasta el límite elástico. No hay `Sy`.
- **`E` está medido a flexión** y no corrige la flecha por cortante: según el manual, con esa corrección sube un 10 %.
- **La densidad es calculada.** El manual da la densidad relativa y Sextant aplica sus ecuaciones 4–11 y 4–12. La ficha dice con qué dato. En verde no se da, porque depende del agua que lleve la madera.
- Se encuentran por el nombre inglés del manual y muchas también en español: `material('White oak')`, `material('roble blanco americano')`, `material('Sitka spruce', form='Canadá')`.

### Qué valores son: polímeros de altas prestaciones

Son 14 termoplásticos de altas prestaciones (PEEK, PPS, PEI, PSU, PES, poliimidas…), sin refuerzo y a 25 °C. Salen de N. J. Johnston y P. M. Hergenrother, *High Performance Thermoplastics: A Review of Neat Resin and Composite Properties*, NASA TM-89104, 1987, tabla IV.

- **Son valores típicos, sacados casi todos de catálogos de fabricantes**, como dice el propio informe. Cambian con el grado, el proceso, la temperatura y la velocidad de carga.
- **No tienen densidad**, porque el informe no la da: no entran en los índices ni en los diagramas con `rho`. Sí en los demás, como `Sy/E`.
- La ficha da también la temperatura de transición vítrea (Tg) y avisa si `E` es a flexión o si el alargamiento es «más de» lo que se indica.

### Qué valores son: plásticos comunes

Son 56 plásticos (PE, PP, PVC, PS, ABS, PC, PMMA, POM, PTFE, nailon, epoxi, poliéster…), con y sin fibra de vidrio. Salen del **MIL-HDBK-700A** (*Military Standardization Handbook: Plastics*, U.S. Department of Defense, 17 de marzo de 1975), tabla II. Antes de usarlos, ten en cuenta:

- **Sirven para comparar y preseleccionar, no para calcular.** El manual es de 1975 y no dice de dónde salen sus valores. Para dimensionar una pieza, usa la hoja técnica del fabricante.
- **El manual da rangos, y el valor es el punto medio**, calculado por Sextant. La ficha enseña también el rango: el PP tiene `E` = 1.33 GPa (1.1–1.55). Un rango ancho quiere decir que el dato cambia mucho de un grado a otro.
- **`Su` es la resistencia a tracción**, que puede ser la del límite elástico o la de rotura: el manual no lo distingue. No hay `Sy`, así que los índices y filtros con `Sy` no los incluyen; usa `Su`.
- **El nailon absorbe agua y pierde rigidez.** Cuando el manual lo distingue, la ficha da los valores en seco y añade en las notas los del 50 % de humedad relativa: el módulo del nailon 6 baja de 2.72 a 0.965 GPa.
- **Faltan los de la página 61**, que no se puede leer en el escaneo: otros acrílicos, los alílicos y el butadieno-estireno. Un valor suelto que no se lee bien o que parece una errata se ha dejado vacío, y la ficha lo dice.
- Se encuentran por sus siglas o por su nombre: `material('PP')`, `material('PEAD')`, `material('nailon 6')`. Sale el grado básico, sin refuerzo; `buscar_material('PP')` los lista todos.

### Cómo se han comprobado

**Metales.** Los datos se extraen del PDF con un programa (`tools/extraer_mil_hdbk_5j.py`), no a mano. Las filas se han comparado con otro lector de PDF y con la edición anterior (MIL-HDBK-5H, 1998). Las diferencias se han revisado una a una: son correcciones de la 5J o celdas que cubren varias columnas. Se ha contrastado además una muestra con hojas de fabricantes.

Se han dejado fuera las columnas que en el propio manual no son coherentes (por ejemplo, una base A mayor que la B), las tablas sin base estadística y los laminados con fibra.

**Compuestos.** También se extraen con un programa (`tools/extraer_mil_hdbk_17_2f.py`). Las 1337 medias comparadas con otro lector de PDF coinciden, y también 807 de las 814 comparadas con la edición anterior (MIL-HDBK-17-2E, 1999); las otras 7 son de ensayos que no se recogen aquí o de una columna que la 2E parte en dos. Dos alargamientos del HITEX 33 6k/E7K8 se han dejado vacíos, porque en el propio manual no cuadran con su módulo y su resistencia.

**Cerámicas y corrosión.** Los informes del NIST y el de Woods Hole son escaneos: sus tablas se han copiado mirando la página (`tools/ceramicas.py` y `tools/corrosion.py`) y las de cerámicas se han contrastado con un OCR. No se usan las bases SRD del NIST, que tienen derechos de autor.

**Maderas.** Se extraen con un programa (`tools/extraer_wood_handbook.py`). El manual da cada tabla dos veces, en unidades métricas y en inglesas, y se han comparado los 2459 valores: 8 no cuadran entre sí, y su ficha lo dice. En la tabla 5–3 se usa el inglés, que es el original según el manual; en la 5–4 no se sabe cuál es el bueno y se deja vacío.

**Polímeros de altas prestaciones.** El informe es un escaneo y su tabla se ha copiado mirando la página (`tools/polimeros.py`).

**Plásticos comunes.** El manual también es un escaneo y se ha copiado mirando cada página (`tools/plasticos.py`). De 267 valores comparados con un OCR, 249 coinciden; los otros 18 se han revisado ampliando la página. Además, 80 de los 89 comparados con un informe del CERN (MPS/Int. CO 66-25, 1966) son compatibles con él. La diferencia más clara es el módulo del POM homopolímero: 5.2 × 10⁵ psi en el manual y 1.78 × 10⁵ psi en el del CERN. Se ha dejado el del manual.

### Tus propios materiales

Guarda archivos CSV en `~/.config/sextant/materials/`. Las columnas llevan los nombres de las propiedades y son obligatorias `alloy` y `source`:

```text
alloy,family,E,rho,Sy,Su,kind,source
PLA,Polímero,3.5,1240,,50,típico,"Hoja técnica del fabricante, 2025"
```

Si un ranking mezcla mínimos de diseño con otros tipos de valor (`kind`), avisa. Los números de este ejemplo son inventados.

## Tabla periódica

`sextant elements`, o «Tabla periódica» en `Ctrl+P`, abre los 118 elementos con sus propiedades: masa, grupo, configuración electrónica, estados de oxidación, electronegatividad, radio, ionización, afinidad, fusión, ebullición y densidad.

<img src="capturas/tabla-periodica.svg" alt="Tabla periódica con el hierro elegido, sus propiedades y su último orbital" width="100%">

| Tecla | Qué hace |
|---|---|
| flechas o ratón | elegir un elemento |
| escribir un símbolo | ir a él: `f` `e` → Fe |
| `espacio` | cambiar entre la tabla normal (18 columnas) y la ampliada (32), con lantánidos y actínidos en su sitio |
| `Tab` | ver sus orbitales en 3D |
| `Enter` | enviarlo a la Hoja: `el_Fe1 = elemento('Fe')` |
| `Ctrl+N` | el resto de los datos, si la terminal es baja |
| `Esc` | volver |

`sextant elements Fe` da los datos sin abrir la pantalla. En la Hoja, `elemento('Fe').mass` es la masa atómica con su unidad.

### Orbitales

`Tab` abre los orbitales del elemento elegido, girando en 3D. A la derecha salen las subcapas en orden de llenado, con sus electrones (↑↓).

<img src="capturas/orbitales.svg" alt="Orbital 3d z² del hierro en 3D y, a la derecha, sus subcapas con los electrones" width="100%">

| Tecla | Qué hace |
|---|---|
| `↑` `↓` | cambiar de subcapa: 4s, 3d… |
| `←` `→` | cambiar de orbital dentro de ella: 3d z², 3d xz… |
| `espacio` | parar o seguir girando |
| `Tab` o `Esc` | volver a la tabla |

Cada punto es una posición posible del electrón, sorteada según |ψ|²: donde hay más puntos es más probable encontrarlo. Los dos colores, con + y −, son el signo de ψ.

**Es una aproximación:** son orbitales hidrogenoides, la solución exacta para un solo electrón, con la carga efectiva de las reglas de Slater. En un átomo con más electrones, la forma orienta bien, pero el tamaño es aproximado. Los electrones de cada subcapa se reparten con la regla de Hund.

### Fuentes

En la tabla ampliada, el grupo 3 es Sc, Y, Lu y Lr. **Fuentes:** masas, IUPAC/CIAAW; energías de ionización, NIST; lo demás, PubChem. Los valores de PubChem que otra base de datos no confirma se dejan vacíos.
