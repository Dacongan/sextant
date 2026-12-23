# Materiales y tabla periódica

## Materiales

Sextant trae las propiedades de unas cien aleaciones (aceros, aceros inoxidables, aluminio, magnesio, titanio, superaleaciones, berilio, cobre y cobalto-níquel) y de 39 materiales compuestos, casi todos de fibra de carbono. Contando cada tratamiento por separado, son 335 materiales. **Cada resultado dice de dónde sale**, con la tabla y la página, para poder citarlo.

### Catálogo

`sextant materials`, o «Materiales» en `Ctrl+P`, abre el catálogo. A la izquierda están los materiales por familias; a la derecha, la ficha del elegido con su fuente, su sitio en el diagrama de Ashby y su curva de tensión-deformación.

<img src="capturas/materiales.svg" alt="Catálogo de materiales con el aluminio 7075 elegido: la lista por familias, la ficha con su fuente, el diagrama E-rho y la curva de tensión-deformación" width="100%">

El buscador admite un nombre (`7075`), una familia (`titanio`) o un filtro (`rho<3000 and Sy>400`).

| Tecla | Qué hace |
|---|---|
| `↑` `↓` | cambiar de material |
| `Tab` / `Shift+Tab` | cambiar de variante: forma, espesor, base y dirección, o temperatura y humedad en los compuestos |
| `Enter` | enviarlo a la Hoja: `m1 = material('7075 T6', …)`. Sobre una familia, la abre o la cierra |
| `Ctrl+T` | cambiar de diagrama: E-ρ, Su-ρ, Su-E y, si no cabe a la vez, la curva o la ficha |
| `Ctrl+G` | ampliar el diagrama; allí, `e` lo exporta a PDF, SVG o PNG |
| `Ctrl+Y` | ampliar la curva de tensión-deformación |
| `Ctrl+N` | el resto de la ficha, si no cabe entera |
| `Esc` | volver |

Con 140 columnas o más se ven los dos dibujos a la vez.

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
| `sextant materials 7075-T651 --curve` | `tension_deformacion('7075-T651')` | curva de tensión-deformación |

En la Hoja, las propiedades llevan sus unidades y se usan como cualquier variable:

```text
m = material('7075-T651', t=10 [mm])
F = 20 [kN]
A = (F / m.Sy) [mm^2]
```

**Propiedades:** `E` y `G` en GPa; `Sy` (límite elástico), `Su` (rotura), `Sc` (límite elástico a compresión) y `Ss` (rotura a cortante) en MPa; `rho` en kg/m³; `nu`; `el` (alargamiento) en %; en los compuestos, también `Scu` (rotura a compresión) e `ILSS` (cortante interlaminar) en MPa, y `temp` (temperatura del ensayo) en °C; `t_min` y `t_max` (espesor) en mm. En los filtros valen también los textos, entre comillas: `family=='Titanio'`, `basis=='A'`, `direction=='L'`.

<img src="capturas/ashby.svg" alt="Diagrama de Ashby del módulo de Young frente a la densidad de los metales, por familias, con la recta del índice" width="100%">

### Curva de tensión-deformación

**Es una curva calculada, no ensayada.** Sirve para ver la forma y comparar; no para calcular con ella en la zona plástica.

- **Metales:** la ecuación de Ramberg-Osgood, ε = σ/E + 0.002·(σ/Sy)ⁿ, con el exponente n que hace que en la rotura (Su) la deformación plástica sea el alargamiento del manual. Ese alargamiento incluye la estricción, así que la curva es solo aproximada cerca de la rotura (W. Ramberg y W. R. Osgood, NACA TN-902, 1943).
- **Si falta el alargamiento** en esa dirección, se toma el de otra dirección de la misma pieza y el título lo dice. Si no hay ninguno, solo se dibuja el tramo elástico.
- **Compuestos:** una recta hasta la rotura.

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

### Cómo se han comprobado

**Metales.** Los datos se extraen del PDF con un programa (`tools/extraer_mil_hdbk_5j.py`), no a mano. Las filas se han comparado con otro lector de PDF y con la edición anterior (MIL-HDBK-5H, 1998). Las diferencias se han revisado una a una: son correcciones de la 5J o celdas que cubren varias columnas. Se ha contrastado además una muestra con hojas de fabricantes.

Se han dejado fuera las columnas que en el propio manual no son coherentes (por ejemplo, una base A mayor que la B), las tablas sin base estadística y los laminados con fibra.

**Compuestos.** También se extraen con un programa (`tools/extraer_mil_hdbk_17_2f.py`). Las 1337 medias comparadas con otro lector de PDF coinciden, y también 807 de las 814 comparadas con la edición anterior (MIL-HDBK-17-2E, 1999); las otras 7 son de ensayos que no se recogen aquí o de una columna que la 2E parte en dos. Dos alargamientos del HITEX 33 6k/E7K8 se han dejado vacíos, porque en el propio manual no cuadran con su módulo y su resistencia.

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

Cada punto es una posición posible del electrón, sorteada según |ψ|²: donde hay más puntos es más probable encontrarlo. Los dos colores son el signo de ψ.

**Es una aproximación:** son orbitales hidrogenoides, la solución exacta para un solo electrón, con la carga efectiva de las reglas de Slater. En un átomo con más electrones, la forma orienta bien, pero el tamaño es aproximado. Los electrones de cada subcapa se reparten con la regla de Hund.

### Fuentes

En la tabla ampliada, el grupo 3 es Sc, Y, Lu y Lr. **Fuentes:** masas, IUPAC/CIAAW; energías de ionización, NIST; lo demás, PubChem. Los valores de PubChem que otra base de datos no confirma se dejan vacíos.
