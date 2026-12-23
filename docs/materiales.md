# Materiales y tabla periódica

## Materiales

Sextant trae unas 2600 filas de propiedades de unas cien aleaciones: aceros, aceros inoxidables, aluminio, magnesio, titanio, superaleaciones, berilio, cobre y cobalto-níquel. **Cada resultado dice de dónde sale**, con la tabla y la página, para poder citarlo.

| En la terminal | En la Hoja | Qué hace |
|---|---|---|
| `sextant materials 7075-T651 --t 10mm` | `material('7075-T651', t=10 [mm])` | ficha del material |
| | `buscar_material('17-4PH')` | lista todos los tratamientos de una aleación |
| `sextant materials --where "rho<3000 and Sy>400"` | `buscar_material(where='rho<3000 and Sy>400')` | filtra |
| `sextant materials --index "E^0.5/rho" --top 5` | `ranking('E^0.5/rho', top=5)` | ordena por un índice de Ashby |
| `sextant materials --diagram E-rho --index "E^0.5/rho"` | `ashby('E-rho', 'E^0.5/rho')` | diagrama de Ashby (en la Hoja, `Ctrl+G`) |
| `sextant materials 7075-T6 --bibtex` | `referencia('7075-T6', bibtex=True)` | referencia para la bibliografía |
| | `indices()` | los índices más habituales |

En la Hoja, las propiedades llevan sus unidades y se usan como cualquier variable:

```text
m = material('7075-T651', t=10 [mm])
F = 20 [kN]
A = (F / m.Sy) [mm^2]
```

**Propiedades:** `E` y `G` en GPa; `Sy` (límite elástico), `Su` (rotura), `Sc` (límite elástico a compresión) y `Ss` (rotura a cortante) en MPa; `rho` en kg/m³; `nu`; `el` (alargamiento) en %; `t_min` y `t_max` (espesor) en mm. En los filtros valen también los textos, entre comillas: `family=='Titanio'`, `basis=='A'`, `direction=='L'`.

<img src="capturas/ashby.svg" alt="Diagrama de Ashby del módulo de Young frente a la densidad de los metales, por familias, con la recta del índice" width="100%">

### Qué valores son

Salen del **MIL-HDBK-5J** (*Metallic Materials and Elements for Aerospace Vehicle Structures*, U.S. Department of Defense, 31 de enero de 2003), de difusión pública sin límite. Antes de usarlos, ten en cuenta:

- **Son mínimos de diseño, no valores típicos.** Una hoja de fabricante suele dar números más altos. La base **A** la supera el 99 % de la población y la **B**, el 90 %, las dos con un 95 % de confianza; la **S** es el mínimo de la especificación.
- **El manual ya no está en vigor:** lo sustituye el MMPDS. Sirve para estudiar, comparar y predimensionar, no para certificar.
- Una misma aleación tiene muchas variantes (forma, espesor, base y dirección del grano: L, LT o ST). La ficha enseña **la de menor límite elástico** y cuántas hay; se acota con `form`, `t`, `basis` y `direction`. El ranking toma de cada material su variante más desfavorable.
- Un dato que el manual no da sale como «—». No se rellena con otra fuente.

### Cómo se han comprobado

Los datos se extraen del PDF con un programa (`tools/extraer_mil_hdbk_5j.py`), no a mano. Las filas se han comparado con otro lector de PDF y con la edición anterior (MIL-HDBK-5H, 1998). Las diferencias se han revisado una a una: son correcciones de la 5J o celdas que cubren varias columnas. Se ha contrastado además una muestra con hojas de fabricantes.

Se han dejado fuera las columnas que en el propio manual no son coherentes (por ejemplo, una base A mayor que la B), las tablas sin base estadística y los laminados con fibra.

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
| `RePág` y `AvPág` | el resto de los datos, si la terminal es baja |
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
