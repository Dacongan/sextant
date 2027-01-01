# Cómo funciona por dentro

```mermaid
flowchart TB
    U(["Tú"]) --> CLI["<b>cli.py</b><br/>sextant calc · solve · thermo · table · psychro · units · plot"]
    U --> TUI["<b>tui/</b><br/>la Hoja, menú Ctrl+F, visor de gráficas<br/>y herramientas de Ctrl+P"]
    TUI --> SH["<b>sheet.py · solver.py</b><br/>Hoja por líneas y sistemas de ecuaciones"]
    CLI --> SH
    SH --> EV["<b>evaluator.py</b><br/>expresiones, con lista cerrada de funciones"]
    CLI --> EV
    CLI --> FMT["<b>format.py</b><br/>cómo se muestra cada resultado"]
    TUI --> FMT
    EV --> MOD
    TUI --> MOD
    subgraph MOD["modules/ · funciones puras, sin print ni interfaz"]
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
    PL --> L5[("matplotlib, al exportar")]
    UN --> L4[("Pint")]
```

Las ideas que guían el código:

1. **Las matemáticas no se programan a mano.** Las hacen librerías probadas durante años: SymPy (simbólico), NumPy (numérico), CoolProp (propiedades termodinámicas) y Pint (unidades). Sextant es la capa de interfaz, los atajos y el formato.
2. **Cálculo y presentación separados.** Cada módulo de `modules/` es un archivo de funciones puras: reciben datos y devuelven resultados. La interfaz y la línea de comandos llaman a esas mismas funciones, así que cada cálculo está escrito una sola vez.
3. **Un módulo, una categoría.** Cada módulo declara su categoría (`CATEGORY`, y `CATEGORY_ORDER` para su posición) y sus funciones se usan desde la Hoja. El menú `Ctrl+F` genera sus formularios solo, a partir de la firma y la descripción de cada función. Las herramientas de `Ctrl+P` (Termodinámica, Psicrometría, Materiales, Tabla periódica e Ingeniería naval) tienen además su propia pantalla, dada de alta en `TOOLS`, en `tui/app.py`.
4. **Arranque rápido.** SymPy, CoolProp y Pint se importan la primera vez que hacen falta, no al abrir. La interfaz los precarga en segundo plano mientras empiezas a escribir. Hay tests que comprueban que una cuenta sencilla no carga SymPy y que importar los módulos no carga CoolProp ni Pint.
5. **Solo terminal y solo Python.** Sin navegador ni ventanas, y nada que compilar. La única excepción es la vista previa en PDF de un circuito o de una estructura, y solo cuando se pide.
6. **Dos idiomas, un solo original.** En el código, cada texto que ve el usuario se escribe en español dentro de `tr(...)`, y su versión en inglés está en `english.py`. Un test falla si falta alguna. Los archivos de datos se traducen al leerlos, sin tocar sus cifras.

```
src/sextant/
├── cli.py              línea de comandos (Typer)
├── evaluator.py        expresiones: modo rápido o simbólico y atajos
├── sheet.py            Hoja: líneas, unidades entre corchetes, dependencias y archivos .sx
├── menu.py             menú de funciones (Ctrl+F) y autocompletado con Tab
├── solver.py           resuelve las ecuaciones de la Hoja: despeje y sistemas por bloques
├── uncertainty.py      incertidumbres: V = 230 ± 2 [V]
├── columns.py          columnas de datos: cuentas fila a fila
├── csv_columns.py      columnas de un CSV, con la unidad y el ± de sus cabeceras
├── latex.py            la hoja en LaTeX: sextant latex y Ctrl+L
├── report.py           una carpeta de hojas, para citar sus valores: sextant informe
├── report_tex.py       y sus órdenes de LaTeX: \sx, \sxtabla...
├── circuits.py         circuitos: modelo, conexiones y código circuitikz
├── circuit_shapes.py   circuitos: símbolos con el mismo trazo en la pantalla y en el papel
├── circuit_edit.py     circuitos: mover, girar, duplicar... sin desconectar nada
├── circuit_connections.py  y la comprobación de que ha sido así
├── circuit_file.py     circuitos: archivos .sxc
├── circuit_solver.py   circuitos: el resolvedor, por análisis nodal modificado
├── circuit_thevenin.py circuitos: equivalentes de Thévenin y de Norton
├── circuit_unknown.py  circuitos: hallar un valor escrito como ?
├── circuit_report.py   circuitos: resultados y pasos en texto
├── circuit_report_latex.py  y en LaTeX
├── circuit_sheet.py    circuitos: sus datos y ecuaciones, a la Hoja
├── structures.py       estructuras planas: modelo, escala, cotas y comprobaciones
├── structure_shapes.py estructuras: los trazos de cada elemento en la pantalla
├── structure_edit.py   estructuras: mover, girar, alargar... con lo que va en cada barra
├── structure_layout.py estructuras: dónde va cada cosa en el papel, sin que nada se pise
├── structure_latex.py  estructuras: TikZ suelto o con las macros de data/sextant_estructuras.sty
├── structure_file.py   estructuras: archivos .sxe
├── structure_sheet.py  estructuras: una viga recta, escrita en la Hoja como viga(...)
├── preview.py          vista previa en PDF de un circuito o de una estructura
├── format.py           salida: complejos en polar, tablas, unidades
├── i18n.py             idioma: tr(...) y qué idioma se usa
├── names.py            nombres de las funciones en inglés
├── english.py          los textos en inglés
├── data_english.py     los textos de los archivos de datos en inglés
├── tui/                interfaz (Textual): app, tema, Hoja, visor de gráficas y herramientas
└── modules/
    ├── phasors.py      complejos y fasores
    ├── three_phase.py  trifásica en estrella y en triángulo, y condensadores
    ├── systems.py      sistemas de ecuaciones
    ├── thermo.py       estados, saturación, campana y tablas (CoolProp)
    ├── psychro.py      aire húmedo, procesos y diagrama (CoolProp)
    ├── calculus.py     primitivas, integrales, límites; trapecios y Simpson
    ├── odes.py         EDOs: dsolve, Euler, Heun, punto medio y RK4
    ├── laplace.py      transformada de Laplace directa e inversa, con pasos
    ├── plot.py         gráficas 2D y 3D; exportar a PDF, SVG y PNG
    ├── stats.py        distribuciones, intervalos, contrastes y ajustes (SciPy)
    ├── materials.py    metales, compuestos, cerámicas, maderas y polímeros, filtros, índices y diagramas de Ashby
    ├── elements.py     tabla periódica
    ├── naval.py        hidrostática con datos tabulados (Simpson y trapecios), estabilidad inicial y curva GZ
    ├── sections.py     secciones: centroide, inercias, Steiner, módulos resistentes y Q
    ├── beams.py        vigas: reacciones, N, V, M, tensiones, giros y flecha, con Beam de SymPy
    ├── stresses.py     tensiones en un punto: círculo de Mohr, Von Mises, Tresca y el peor punto de una viga
    ├── buckling.py     pandeo: Euler, Johnson-Ostenfeld y Eurocódigo 3
    └── units.py        unidades (Pint)
```

## Desarrollo

```console
git clone https://github.com/Dacongan/sextant
cd sextant
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

- **Capturas del README:** se regeneran con `python docs/capturas.py`, que abre la app real y guarda cada pantalla en `docs/capturas/`; con `--lang en`, en inglés en `docs/en/screenshots/`.
- **Demo animada del README:** se regenera con `vhs docs/demo.tape` y, en inglés, `vhs docs/en/demo.tape` (hace falta [VHS](https://github.com/charmbracelet/vhs) y ttyd: `brew install vhs ttyd`; no son dependencias de Sextant).
- **Esta documentación:** `mkdocs serve` la abre en local y `mkdocs build --strict` comprueba los enlaces; con `-f mkdocs.en.yml`, la inglesa. Se publica sola en GitHub Pages al subir cambios en `docs/` a `main`. Los estilos y el arranque de KaTeX, que dibuja las fórmulas, están en `web/assets/`, comunes a los dos idiomas.
- **Bloques de la Hoja en la web:** <code>```sx</code> sigue a los anteriores de su página, <code>```sx-sheet</code> es una hoja suelta y <code>```sx-solve</code> se resuelve con Ctrl+R. El resultado va detrás de `//`, y `tests/test_web.py` comprueba que es el que sale.
- **Añadir un módulo:** mira [CONTRIBUTING.es.md](https://github.com/Dacongan/sextant/blob/main/CONTRIBUTING.es.md).
