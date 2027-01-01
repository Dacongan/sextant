"""Los textos de Sextant en inglés: {texto en español: traducción}.

Cada clave es el texto tal cual sale en el código dentro de tr(...), o la primera línea del
docstring de una función del menú. Los huecos {} van en el mismo orden; si el inglés pide
otro, se numeran: {1} de {0}. tests/test_i18n.py avisa si falta o sobra alguno.
"""

ENGLISH = {
    # --- cli.py ---
    "Sextant: calculadora de ingeniería para la terminal.":
        "Sextant: an engineering calculator for the terminal.",
    "Ejemplos:\n\n"
    "  sextant                         abre la interfaz en la Hoja\n\n"
    "  sextant ciclo.sx                abre esa hoja (alias: sextant hoja ciclo.sx)\n\n"
    "  sextant solve ciclo.sx          resuelve la hoja como sistema (alias: resolver)\n\n"
    "  sextant latex ciclo.sx          exporta la hoja a LaTeX (ciclo.tex)\n\n"
    "  sextant informe hojas/          sus valores, para citarlos en LaTeX (alias: report)\n\n"
    '  sextant calc "(3+4j)*(2-1j)"    resultado directo\n\n'
    '  sx calc "solve(x^2-4, x)"       alias corto\n\n'
    "  sextant thermo agua P=10 T=300  estado del agua (alias: termo)\n\n"
    "  sextant psychro T=25 HR=50      aire húmedo (alias: psicro)\n\n"
    "  sextant naval                   casco en 3D, hidrostáticas y estabilidad\n\n"
    "  sextant circuits filtro.sxc     dibuja un circuito y da su código circuitikz (alias: circuitos)\n\n"
    "  sextant structures viga.sxe     dibuja una viga o un pórtico y da su código TikZ (alias: estructuras)\n\n"
    "  sextant materials 7075-T6       propiedades y su fuente (alias: materiales)\n\n"
    "  sextant elements                tabla periódica (alias: elementos)\n\n"
    '  sextant units "250 MPa" ksi     cambia de unidad (alias: unidades)\n\n'
    '  sextant plot "x*y, (x,-1,1), (y,-1,1)"  gráfica 2D o 3D\n\n'
    "  sextant --theme ansi-dark       otro tema solo esta vez (el de Ctrl+P se guarda)\n\n"
    "  sextant --lang en               en inglés solo esta vez (el de Ctrl+P se guarda)\n\n"
    "{}":
        "Examples:\n\n"
        "  sextant                         opens the interface on the Sheet\n\n"
        "  sextant cycle.sx                opens that sheet (same as: sextant sheet cycle.sx)"
        "\n\n"
        "  sextant solve cycle.sx          solves the sheet as a system of equations\n\n"
        "  sextant latex cycle.sx          exports the sheet to LaTeX (cycle.tex)\n\n"
        "  sextant report sheets/          their values, to cite them in LaTeX (alias: informe)\n\n"
        '  sextant calc "(3+4j)*(2-1j)"    direct result\n\n'
        '  sx calc "solve(x^2-4, x)"       short alias\n\n'
        "  sextant thermo water P=10 T=300 state of water\n\n"
        "  sextant psychro T=25 RH=50      moist air\n\n"
        "  sextant naval                   3D hull, hydrostatics and stability\n\n"
        "  sextant circuits filter.sxc     draws a circuit and gives its circuitikz code\n\n"
        "  sextant structures beam.sxe     draws a beam or a frame and gives its TikZ code (alias: estructuras)\n\n"
        "  sextant materials 7075-T6       properties and their source\n\n"
        "  sextant elements                periodic table\n\n"
        '  sextant units "250 MPa" ksi     converts units\n\n'
        '  sextant plot "x*y, (x,-1,1), (y,-1,1)"  2D or 3D plot\n\n'
        "  sextant --theme ansi-dark       another theme just this once (the Ctrl+P one is "
        "saved)\n\n"
        "  sextant --lang es               in Spanish just this once (the Ctrl+P one is saved)"
        "\n\n"
        "{}",
    "no existe ese archivo": "that file does not exist",
    "Muestra la versión y el autor.": "Shows the version and the author.",
    "Tema de la interfaz solo para esta vez (sextant, ansi-dark...). El que eliges con Ctrl+P "
    "se guarda.":
        "Interface theme just for this run (sextant, ansi-dark...). The one you pick with "
        "Ctrl+P is saved.",
    "Idioma solo para esta vez: es o en. El que eliges con Ctrl+P se guarda.":
        "Language just for this run: es or en. The one you pick with Ctrl+P is saved.",
    "[red]Error:[/red] no hay idioma «{}». Idiomas: {}":
        '[red]Error:[/red] there is no language "{}". Languages: {}',
    "[red]Error:[/red] no hay ningún tema «{}». Temas: {}":
        '[red]Error:[/red] there is no theme "{}". Themes: {}',
    "Ejemplos:\n\n"
    "  sextant hoja ciclo.sx   abre la hoja (si no existe, se crea al guardar)\n\n"
    "  sextant ciclo.sx        lo mismo\n\n"
    "En la Hoja: Ctrl+S guarda, Ctrl+O abre otra, Ctrl+G abre la gráfica de la línea\n"
    "y Ctrl+R (o F2) resuelve la hoja entera como un sistema de ecuaciones.":
        "Examples:\n\n"
        "  sextant sheet cycle.sx  opens the sheet (if it does not exist, saving creates it)\n\n"
        "  sextant cycle.sx        the same\n\n"
        "In the Sheet: Ctrl+S saves, Ctrl+O opens another one, Ctrl+G opens the plot of the line"
        "\n"
        "and Ctrl+R (or F2) solves the whole sheet as a system of equations.",
    "Abre la interfaz en la Hoja con un archivo .sx.":
        "Opens the interface on the Sheet with an .sx file.",
    "Archivo .sx de la hoja.": ".sx file of the sheet.",
    "Ejemplos:\n\n"
    "  sextant solve ciclo.sx      tabla con la solución, los bloques y los residuos\n\n"
    "  sextant resolver ciclo.sx   lo mismo\n\n"
    "  sextant solve rankine.sxt   un ciclo termodinámico: sus estados, trabajos, calores y rendimiento\n\n"
    "En el archivo, cada línea con «=» es una ecuación, en cualquier orden.\n"
    "T2 ~ 300 [C] da un valor inicial y 0 <= x2 <= 1 (o x2 >= 0) unos límites.":
        "Examples:\n\n"
        "  sextant solve cycle.sx      table with the solution, the blocks and the residuals\n\n"
        "  sextant solve rankine.sxt   a thermodynamic cycle: its states, work, heat and efficiency\n\n"
        'In the file, each line with "=" is an equation, in any order.\n'
        "T2 ~ 300 [C] gives an initial value and 0 <= x2 <= 1 (or x2 >= 0) sets limits.",
    "Resuelve una hoja .sx como sistema de ecuaciones, o un ciclo .sxt, sin abrir la interfaz.":
        "Solves an .sx sheet as a system of equations, or an .sxt cycle, without opening the interface.",
    "[red]Error:[/red] no se pudo abrir {}: {}": "[red]Error:[/red] could not open {}: {}",
    "[yellow]Aviso:[/yellow] {}": "[yellow]Warning:[/yellow] {}",
    "Solución de {}": "Solution of {}",
    "variable": "variable",
    "valor": "value",
    "\nOtras líneas:": "\nOther lines:",
    "⚠ Línea {}: {}": "⚠ Line {}: {}",
    "\nBloques, en el orden en que se resuelven:": "\nBlocks, in the order they are solved:",
    "Ejemplos:\n\n"
    '  sextant calc "(3+4j)*(2-1j)"\n\n'
    '  sextant calc "sqrt(-4)"\n\n'
    '  sextant calc "sqrt(8)"        (aproximado: 2.8284)\n\n'
    '  sextant calc "solve(x^2-2, x)"  (exacto, con SymPy)':
        "Examples:\n\n"
        '  sextant calc "(3+4j)*(2-1j)"\n\n'
        '  sextant calc "sqrt(-4)"\n\n'
        '  sextant calc "sqrt(8)"        (approximate: 2.8284)\n\n'
        '  sextant calc "solve(x^2-2, x)"  (exact, with SymPy)',
    "Evalúa una expresión y muestra el resultado.":
        "Evaluates an expression and shows the result.",
    "Expresión a evaluar, entre comillas.": "Expression to evaluate, in quotes.",
    "Ejemplos:\n\n"
    '  sextant plot "sin(x), cos(x), (x, 0, 2*pi)"\n\n'
    '  sextant plot "sin(x)*cos(y), (x, -3, 3), (y, -3, 3)"   (3D: gira con las flechas)\n\n'
    '  sextant plot "rk4(x+y, 0, 1, 0.1, 1), euler(x+y, 0, 1, 0.1, 1)"\n\n'
    "En el visor: ←→ azimut, ↑↓ elevación (Mayús: de 1° en 1°), r vista clásica,\n"
    "e exportar a PDF/SVG/PNG con la vista que se ve, Esc salir.\n\n"
    'Sin visor, en texto: sextant calc "plot(sin(x), (x, 0, 2*pi))"':
        "Examples:\n\n"
        '  sextant plot "sin(x), cos(x), (x, 0, 2*pi)"\n\n'
        '  sextant plot "sin(x)*cos(y), (x, -3, 3), (y, -3, 3)"   (3D: rotate it with the arrow '
        "keys)\n\n"
        '  sextant plot "rk4(x+y, 0, 1, 0.1, 1), euler(x+y, 0, 1, 0.1, 1)"\n\n'
        "In the viewer: ←→ azimuth, ↑↓ elevation (Shift: 1° at a time), r default view,\n"
        "e exports the current view to PDF/SVG/PNG, Esc quits.\n\n"
        'Without the viewer, as text: sextant calc "plot(sin(x), (x, 0, 2*pi))"',
    "Abre una gráfica 2D o 3D en el visor; en 3D se gira con el teclado.":
        "Opens a 2D or 3D plot in the viewer; in 3D the keyboard rotates it.",
    "Lo que va dentro de plot(...), entre comillas.": "What goes inside plot(...), in quotes.",
    "unidad": "unit",
    "líquido (f)": "liquid (f)",
    "vapor (g)": "vapor (g)",
    "Diagrama guardado en {}": "Diagram saved to {}",
    "Estado o saturación de un fluido. Sin argumentos abre la pantalla de Termodinámica.":
        "State or saturation of a fluid. Without arguments, opens the Thermodynamics screen.",
    "Fluido: agua, R134a, amoniaco, R454B…": "Fluid: water, R134a, ammonia, R454B…",
    "Propiedades: P=10bar T=300C. Con una sola, saturación.":
        "Properties: P=10bar T=300C. With only one, saturation.",
    "Referencia de refrigerantes: ASHRAE, IIR o NBP.":
        "Reference state for refrigerants: ASHRAE, IIR or NBP.",
    "Muestra los fluidos disponibles.": "Lists the available fluids.",
    "Abre el diagrama T-s, p-h, P-v o h-s en el visor.":
        "Opens the T-s, p-h, P-v or h-s diagram in the viewer.",
    "Exporta el diagrama a PDF, SVG o PNG (T-s si no se dice).":
        "Exports the diagram to PDF, SVG or PNG (T-s unless you choose another).",
    "Ejemplos:\n\n"
    "  sextant thermo agua P=10bar T=300C      vapor sobrecalentado\n\n"
    "  sextant thermo R134a P=2bar x=1         vapor saturado\n\n"
    "  sextant thermo agua P=10                saturación a 10 bar\n\n"
    "  sextant thermo R454B T=-10              mezcla: T de burbuja y de rocío\n\n"
    "  sextant thermo R134a T=0 x=0 --ref IIR  otra referencia\n\n"
    "  sextant thermo --lista                  fluidos disponibles\n\n"
    "  sextant thermo agua P=10 T=300 --diagram p-h         diagrama en el visor\n\n"
    "  sextant thermo agua P=10 T=300 --file ts.pdf         diagrama T-s a PDF\n\n"
    "Sin unidad: T en °C, P en bar, h y u en kJ/kg, s en kJ/kg·K, v en m³/kg.":
        "Examples:\n\n"
        "  sextant thermo water P=10bar T=300C     superheated vapor\n\n"
        "  sextant thermo R134a P=2bar x=1         saturated vapor\n\n"
        "  sextant thermo water P=10               saturation at 10 bar\n\n"
        "  sextant thermo R454B T=-10              blend: bubble and dew temperatures\n\n"
        "  sextant thermo R134a T=0 x=0 --ref IIR  another reference state\n\n"
        "  sextant thermo --list                   available fluids\n\n"
        "  sextant thermo water P=10 T=300 --diagram p-h        diagram in the viewer\n\n"
        "  sextant thermo water P=10 T=300 --file ts.pdf        T-s diagram to PDF\n\n"
        "Without a unit: T in °C, P in bar, h and u in kJ/kg, s in kJ/kg·K, v in m³/kg.",
    "Tabla tipo Çengel: saturación por T o por P, vapor sobrecalentado o líquido comprimido.":
        "Çengel-style table: saturation by T or by P, superheated vapor or compressed liquid.",
    "satT, satP, sobrecalentado o liquido.": "satT, satP, superheated or liquid.",
    "Primer valor (T en °C o P en bar, o con unidad).":
        "First value (T in °C or P in bar, or with its unit).",
    "Último valor.": "Last value.",
    "Paso, en la misma unidad.": "Step, in the same unit.",
    "P=10 en las tablas de sobrecalentado y líquido.":
        "P=10 in the superheated and liquid tables.",
    "Solo se admite P=..., para sobrecalentado y líquido":
        "Only P=... is accepted, for superheated and liquid",
    "Ejemplos:\n\n"
    "  sextant table agua satT 0 100 10                  saturación cada 10 °C\n\n"
    "  sextant table agua satP 1 10 1                    saturación de 1 a 10 bar\n\n"
    "  sextant table agua sobrecalentado 200 600 50 P=10 vapor a 10 bar\n\n"
    "  sextant table agua liquido 20 260 20 P=5MPa       líquido comprimido\n\n"
    "  sextant tabla R134a satT -40 40 5                 refrigerante (alias: tabla)\n\n"
    "En las de saturación, el rango es de T (satT) o de P (satP). Máximo 200 filas.":
        "Examples:\n\n"
        "  sextant table water satT 0 100 10                  saturation every 10 °C\n\n"
        "  sextant table water satP 1 10 1                    saturation from 1 to 10 bar\n\n"
        "  sextant table water superheated 200 600 50 P=10    vapor at 10 bar\n\n"
        "  sextant table water liquid 20 260 20 P=5MPa        compressed liquid\n\n"
        "  sextant table R134a satT -40 40 5                  refrigerant\n\n"
        "In the saturation tables, the range is of T (satT) or P (satP). 200 rows at most.",
    "Estado del aire húmedo. Sin argumentos abre la pantalla de Psicrometría.":
        "State of moist air. Without arguments, opens the Psychrometrics screen.",
    "Dos datos: T=25 HR=50. Opcional: P=95kPa o altitud=1500.":
        "Two values: T=25 RH=50. Optional: P=95kPa or altitude=1500.",
    "Abre el diagrama psicrométrico en el visor.": "Opens the psychrometric chart in the viewer.",
    "Exporta el diagrama psicrométrico a PDF, SVG o PNG.":
        "Exports the psychrometric chart to PDF, SVG or PNG.",
    "Ejemplos:\n\n"
    "  sextant psychro T=25 HR=50              aire a 1 atm\n\n"
    "  sextant psychro T=30 Twb=22             con la temperatura húmeda\n\n"
    "  sextant psychro T=25 HR=50 altitud=1500 a 1500 m (atmósfera estándar)\n\n"
    "  sextant psicro T=20 W=8g/kg P=95kPa     alias en español\n\n"
    "  sextant psychro T=30 HR=50 --diagram    diagrama en el visor\n\n"
    "  sextant psychro T=30 HR=50 --file carta.pdf   diagrama a PDF\n\n"
    "Datos: T, Twb (húmeda), Tdp (rocío), HR (%), W (kg/kg a.s.), h (kJ/kg a.s.), v (m³/kg "
    "a.s.).\n\n"
    "Sin unidad: T en °C y P en kPa. Los procesos (mezcla, batería...) se calculan en la Hoja.":
        "Examples:\n\n"
        "  sextant psychro T=25 RH=50              air at 1 atm\n\n"
        "  sextant psychro T=30 Twb=22             with the wet-bulb temperature\n\n"
        "  sextant psychro T=25 RH=50 altitude=1500   at 1500 m (standard atmosphere)\n\n"
        "  sextant psychro T=20 W=8g/kg P=95kPa    at another pressure\n\n"
        "  sextant psychro T=30 RH=50 --diagram    chart in the viewer\n\n"
        "  sextant psychro T=30 RH=50 --file chart.pdf   chart to PDF\n\n"
        "Inputs: T, Twb (wet bulb), Tdp (dew point), RH (%), W (kg/kg d.a.), h (kJ/kg d.a.), v "
        "(m³/kg d.a.).\n\n"
        "Without a unit: T in °C and P in kPa. Processes (mixing, cooling coil...) are "
        "calculated in the Sheet.",
    "Ejemplos:\n\n"
    "  sextant naval                      abre la pantalla con un casco de ejemplo\n\n"
    "  sextant --theme ansi-dark naval    con otro tema\n\n"
    "Flechas o ratón giran el casco, + y - acercan, g/G sube y baja G, a/d escora, c corta,\n"
    "1-7 cambia de vista (2: plano de formas), t enseña las tablas, h lo envía a la Hoja y Esc "
    "vuelve a ella.":
        "Examples:\n\n"
        "  sextant naval                      opens the screen with a sample hull\n\n"
        "  sextant --theme ansi-dark naval    with another theme\n\n"
        "Arrow keys or the mouse rotate the hull, + and - zoom, g/G lowers and raises G, a/d "
        "heels, c cuts,\n"
        "1-7 change the view (2: lines plan), t shows the tables, h sends it to the Sheet and "
        "Esc goes back to it.",
    "Ingeniería naval: casco en 3D con K, B, G y M, hidrostáticas y estabilidad.":
        "Naval engineering: 3D hull with K, B, G and M, hydrostatics and stability.",
    "Ejemplos:\n\n"
    "  sextant circuits               abre el editor, vacío\n\n"
    "  sextant circuits filtro.sxc    abre ese circuito (si no existe, se crea al guardar)\n\n"
    "  sextant filtro.sxc             lo mismo\n\n"
    "Se dibuja con el teclado o el ratón. Ctrl+S guarda, Ctrl+L copia el código circuitikz\n"
    "y Esc vuelve a la Hoja.":
        "Examples:\n\n"
        "  sextant circuits               opens the editor, empty\n\n"
        "  sextant circuits filter.sxc    opens that circuit (if missing, it is created when saving)\n\n"
        "  sextant filter.sxc             the same\n\n"
        "Draw with the keyboard or the mouse. Ctrl+S saves, Ctrl+L copies the circuitikz code\n"
        "and Esc goes back to the Sheet.",
    "Archivo .sxc del circuito.": "The circuit's .sxc file.",
    "Editor de circuitos: se dibujan y salen en código circuitikz.":
        "Circuit editor: draw them and get their circuitikz code.",
    "Ejemplos:\n\n"
    "  sextant elements           abre la tabla periódica\n\n"
    "  sextant elements Fe        las propiedades del hierro (también: hierro o 26)\n\n"
    "Flechas o ratón eligen, escribir un símbolo lleva a él, espacio cambia entre la tabla\n"
    "normal y la ampliada, Enter lo envía a la Hoja y Esc vuelve a ella.":
        "Examples:\n\n"
        "  sextant elements           opens the periodic table\n\n"
        "  sextant elements Fe        the properties of iron (also: iron or 26)\n\n"
        "Arrow keys or the mouse select, typing a symbol jumps to it, space switches between "
        "the standard\n"
        "and the long table, Enter sends it to the Sheet and Esc goes back to it.",
    "Tabla periódica: los 118 elementos y sus propiedades.":
        "Periodic table: the 118 elements and their properties.",
    "Símbolo, nombre o número atómico. Sin él, abre la tabla.":
        "Symbol, name or atomic number. Without it, opens the table.",
    "Materiales: propiedades, filtros e índices de Ashby, siempre con su fuente.":
        "Materials: properties, filters and Ashby indices, always with their source.",
    "Material: 7075-T651, 4130, Ti-6Al-4V… (o parte del nombre).":
        "Material: 7075-T651, 4130, Ti-6Al-4V… (or part of the name).",
    "Ordena por un índice de Ashby: E^0.5/rho.": "Sorts by an Ashby index: E^0.5/rho.",
    'Filtro: "rho<3000 and Sy>300".': 'Filter: "rho<3000 and Sy>300".',
    "Cuántos materiales salen en el ranking.": "How many materials the ranking shows.",
    "Espesor de la pieza: 10mm, 0.5in.": "Thickness of the part: 10mm, 0.5in.",
    "Base del dato: A, B, S o media.": "Basis of the value: A, B, S or mean.",
    "Metales: L, LT o ST. Compuestos y maderas: 1 (fibra) o 2.":
        "Metals: L, LT or ST. Composites and woods: 1 (fiber) or 2.",
    "Compuestos: temperatura del ensayo, en °C.": "Composites: test temperature, in °C.",
    "Compuestos: ensayos con humedad. Maderas: en verde.":
        "Composites: tests with moisture. Woods: green.",
    "Abre su curva de tensión-deformación.": "Opens its stress-strain curve.",
    "Referencia del material en BibTeX.": "BibTeX reference of the material.",
    "Abre un diagrama de Ashby: E-rho, Sy-rho, Sy-E.":
        "Opens an Ashby diagram: E-rho, Sy-rho, Sy-E.",
    "Exporta el diagrama a PDF, SVG o PNG.": "Exports the diagram to PDF, SVG or PNG.",
    "Ejemplos:\n\n"
    "  sextant materials                                 abre el catálogo\n\n"
    "  sextant materials 7075-T651 --t 10mm              ficha del material\n\n"
    "  sextant materials AS4/3501-6 --temp 93 --wet      un compuesto, en caliente y con humedad"
    "\n\n"
    "  sextant materials 7075-T651 --curve               su curva de tensión-deformación\n\n"
    "  sextant materials Ti-6Al-4V --bibtex              su referencia, para la bibliografía\n\n"
    '  sextant materials --where "rho<3000 and Sy>400"   los que cumplen un filtro\n\n'
    '  sextant materials --where "sea>=3 and St>=300"    en agua de mar y con 300 MPa a tracción'
    "\n\n"
    '  sextant materials --index "E^0.5/rho" --top 5     ranking: viga rígida y ligera\n\n'
    '  sextant materials --diagram E-rho --index "E^0.5/rho"   diagrama de Ashby\n\n'
    "  sextant materials --diagram Sy-rho --file sy.pdf  el diagrama, a PDF\n\n"
    "Tus datos: archivos CSV en ~/.config/sextant/materials/":
        "Examples:\n\n"
        "  sextant materials                                 opens the catalog\n\n"
        "  sextant materials 7075-T651 --t 10mm              data sheet of the material\n\n"
        "  sextant materials AS4/3501-6 --temp 93 --wet      a composite, hot and with moisture"
        "\n\n"
        "  sextant materials 7075-T651 --curve               its stress-strain curve\n\n"
        "  sextant materials Ti-6Al-4V --bibtex              its reference, for the bibliography"
        "\n\n"
        '  sextant materials --where "rho<3000 and Sy>400"   the ones that pass a filter\n\n'
        '  sextant materials --where "sea>=3 and St>=300"    in seawater and with 300 MPa in '
        "tension\n\n"
        '  sextant materials --index "E^0.5/rho" --top 5     ranking: light, stiff beam\n\n'
        '  sextant materials --diagram E-rho --index "E^0.5/rho"   Ashby diagram\n\n'
        "  sextant materials --diagram Sy-rho --file sy.pdf  the diagram, to PDF\n\n"
        "Your own data: CSV files in ~/.config/sextant/materials/",
    "Cambia un valor de unidad.": "Converts a value to another unit.",
    'Número con su unidad, entre comillas: "250 MPa".':
        'Number with its unit, in quotes: "250 MPa".',
    "Unidad a la que se pasa: ksi.": "Unit to convert to: ksi.",
    "Ejemplos:\n\n"
    '  sextant units "250 MPa" ksi          36.259 ksi\n\n'
    '  sextant units "1200 cfm" m3/h        caudal\n\n'
    '  sextant units "1 Btu/lb-R" kJ/kg-K   el guion multiplica, como en EES\n\n'
    "  sextant units 25C F                  C y F son grados si las dos son temperaturas\n\n"
    '  sextant unidades "3 TR" kW           lo mismo (alias: unidades)':
        "Examples:\n\n"
        '  sextant units "250 MPa" ksi          36.259 ksi\n\n'
        '  sextant units "1200 cfm" m3/h        flow rate\n\n'
        '  sextant units "1 Btu/lb-R" kJ/kg-K   the hyphen multiplies, as in EES\n\n'
        "  sextant units 25C F                  C and F are degrees if both are temperatures",

    # --- evaluator.py ---
    "agua(P=10, T=300): estado del agua con dos propiedades":
        "water(P=10, T=300): state of water from two properties",
    'sat(P=10) o sat("R134a", T=-10): saturación (agua si no se dice el fluido)':
        'sat(P=10) or sat("R134a", T=-10): saturation (water if no fluid is given)',
    "diagrama(e1, e2, 'p-h') de Termo o diagrama(a1, a2) psicrométrico; file='d.pdf' lo exporta":
        "diagram(e1, e2, 'p-h') of Thermo or psychrometric diagram(a1, a2); file='d.pdf' "
        "exports it",
    "Mezclas estados de Termo y de Psicro: van en diagramas distintos":
        "You are mixing Thermo and Psychro states: they go in different diagrams",
    "Da un solo tipo de diagrama, no {}": "Give a single diagram type, not {}",
    "P y altitude son del diagrama psicrométrico, no de Termo":
        "P and altitude belong to the psychrometric chart, not to Thermo",
    "El diagrama psicrométrico no tiene tipos ni fluido: diagrama(a1, a2)":
        "The psychrometric chart has no types or fluid: diagram(a1, a2)",
    "Da estados, fluid='agua' para la campana sola o 'psicro' para el diagrama psicrométrico "
    "vacío":
        "Give states, fluid='water' for the dome alone or 'psychro' for the empty psychrometric "
        "chart",
    "conj(I): conjugado de un complejo, con su unidad si la tiene":
        "conj(I): conjugate of a complex number, with its unit if it has one",
    "re(S): parte real (P de una potencia compleja), con su unidad si la tiene":
        "re(S): real part (P of a complex power), with its unit if it has one",
    "im(S): parte imaginaria (Q de una potencia compleja), con su unidad si la tiene":
        "im(S): imaginary part (Q of a complex power), with its unit if it has one",
    "Tabla paramétrica con Ctrl+R: barrido(P1, 1 [bar], 9 [bar], eta, n=20)":
        "Parametric table with Ctrl+R: sweep(P1, 1 [bar], 9 [bar], eta, n=20)",
    "barrido(...) va sola en una línea de la Hoja y se calcula con Ctrl+R":
        "sweep(...) goes alone on a line of the Sheet and is calculated with Ctrl+R",
    "Los elementos de una matriz van sin unidad: la unidad va detrás y es la misma para todos, "
    "[1 2; 3 4] [kN]":
        "Matrix elements go without units: the unit goes after the matrix and is the same for "
        "all of them, [1 2; 3 4] [kN]",
    "Fila {}: 1 elemento, se esperaban {}": "Row {}: 1 element, expected {}",
    "Fila {}: {} elementos, se esperaban {}": "Row {}: {} elements, expected {}",
    "Escribe propiedad=valor, por ejemplo P=10 bar (no «{}»)":
        'Write property=value, for example P=10 bar (not "{}")',
    "{} aparece dos veces": "{} appears twice",
    "La coma separa datos: los decimales llevan punto (1.5)":
        "The comma separates values: decimals take a point (1.5)",
    "Las unidades no cuadran: {} frente a {}": "The units do not match: {} versus {}",
    "sin unidad": "no unit",
    "Para sumar o restar 5 grados: T + (5 [ΔC])": "To add or subtract 5 degrees: T + (5 [ΔC])",
    "No se puede comparar un valor con unidad con otro sin ella":
        "A value with a unit cannot be compared with one without it",
    "Con °C o °F esa cuenta es ambigua: pasa antes las temperaturas a kelvin":
        "With °C or °F that calculation is ambiguous: convert the temperatures to kelvin first",
    "Ese valor está fuera del dominio de la función (por ejemplo, log(0))":
        "That value is outside the domain of the function (for example, log(0))",
    "El resultado es demasiado grande": "The result is too large",
    "Los tamaños de las matrices no casan: {}": "The matrix sizes do not match: {}",
    "Falta un operador antes del paréntesis: 3*(4), no 3(4)":
        "An operator is missing before the parenthesis: 3*(4), not 3(4)",
    "Ese valor no tiene elementos: los corchetes [0] son para listas y matrices":
        "That value has no elements: the brackets [0] are for lists and matrices",
    "No hay ningún elemento en esa posición (la primera es la 0)":
        "There is no element at that position (the first one is 0)",
    "A la función le faltan datos: {}": "The function is missing data: {}",
    "A la función le sobran datos": "The function has too much data",
    "El dato «{}» está dos veces: una por su sitio y otra por su nombre":
        "“{}” is given twice: once by its position and once by its name",
    "{}. Se escribe así: {}": "{}. Write it like this: {}",
    "La función no tiene ningún dato llamado «{}»": 'The function has no argument called "{}"',
    "Ese resultado no tiene «{}»": 'That result has no "{}"',
    "Nombre desconocido: {}": "Unknown name: {}",
    "Nombre desconocido: {} (¿quieres decir {}?)": "Unknown name: {} (did you mean {}?)",
    " y ": " and ",
    "Escribe una sola expresión": "Write a single expression",
    "Solo se admite asignar a un nombre: a = ...": "You can only assign to a name: a = ...",
    "Solo se admiten expresiones y asignaciones": "Only expressions and assignments are accepted",
    "Atributo no permitido: {}": "Attribute not allowed: {}",
    "Nombre no permitido: {}": "Name not allowed: {}",
    "Expresión vacía": "Empty expression",
    "Expresión no permitida": "Expression not allowed",
    "Sintaxis no válida": "Invalid syntax",
    "División por cero": "Division by zero",

    # --- format.py ---
    "Barrido de {}: {} puntos de {} a {}": "Sweep of {}: {} points from {} to {}",
    "▸ tabla de {} puntos": "▸ table of {} points",
    "⚠ Puntos sin solución: {} de {}": "⚠ Points without a solution: {} of {}",
    "Guardado en {}": "Saved to {}",
    "▸ gráfica {}D": "▸ {}D plot",

    # --- sheet.py ---
    ". El [{}] del final es la unidad de toda la línea; para ponerla solo al número: {}":
        ". The final [{}] is the unit of the whole line; to give it only to the number: {}",
    "{} es un nombre del evaluador, no una variable de la hoja":
        "{} is a name of the evaluator, not a variable of the sheet",
    "✓ dentro": "✓ within limits",
    "✗ {} = {}: fuera": "✗ {} = {}: out of limits",
    "es una tabla paramétrica: Ctrl+R la calcula":
        "this is a parametric table: Ctrl+R calculates it",
    "forma parte de un sistema (sin valor: {}); Ctrl+R resuelve la hoja entera":
        "belongs to a system (no value: {}); Ctrl+R solves the whole sheet",
    "La hoja no tiene ecuaciones que resolver (líneas con «=»)":
        'The sheet has no equations to solve (lines with "=")',
    "{} tiene valor inicial, pero no sale en ninguna ecuación":
        "{} has an initial value, but it is not in any equation",
    "{} tiene límites, pero no sale en ninguna ecuación":
        "{} has limits, but it is not in any equation",
    "resuelve {} · {}": "solves {} · {}",
    "bloque de {} ({}) · {}": "block of {} ({}) · {}",
    "línea {}": "line {}",
    "líneas {}": "lines {}",
    "1 incógnita": "1 unknown",
    "{} incógnitas": "{} unknowns",
    "{} en 1 bloque": "{} in 1 block",
    "{} en {} bloques": "{} in {} blocks",
    "residuo máximo {:.1e} (línea {})": "maximum residual {:.1e} (line {})",
    "⚠ por encima de {:g} en la línea {}": "⚠ above {:g} on line {}",
    "⚠ por encima de {:g} en las líneas {}": "⚠ above {:g} on lines {}",
    "Esta hoja usa el formato {} y este Sextant {} solo lee hasta el {}: puede que algunas "
    "líneas no funcionen. Actualiza Sextant. Si la guardas, se guardará con un formato anterior.":
        "This sheet uses format {} and this Sextant {} only reads up to {}: some lines may not "
        "work. Update Sextant. If you save it, it will be saved in an older format.",

    # --- solver.py ---
    "directa": "direct",
    "numérica": "numerical",
    "despejada": "solved",
    "solución numérica": "numerical solution",
    "No se pudo despejar {}: {}. Si {} va dentro de una función (estado, aire...), dale un "
    "valor inicial con su unidad ({} ~ 300 [C], por ejemplo)":
        "Could not solve for {}: {}. If {} goes inside a function (state, air...), give it an "
        "initial value with its unit ({} ~ 300 [C], for example)",
    "Las unidades de la ecuación no son compatibles":
        "The units of the equation are not compatible",
    " (con {} en {})": " (with {} in {})",
    "Las unidades no cuadran{}: el lado izquierdo da {} y el derecho {}":
        "The units do not match{}: the left side gives {} and the right side {}",
    "{} desaparece al despejar: la ecuación no depende de {}":
        "{} cancels out: the equation does not depend on {}",
    "No se pudo despejar {}: {}": "Could not solve for {}: {}",
    ". Dale un valor inicial cercano: {} ~ … [{}]": ". Give it a nearby initial value: {} ~ … [{}]",
    "No se encontró solución para {} (numérica, desde {} = {:g} en SI)":
        "No solution found for {} (numerical, from {} = {:g} in SI)",
    "el resultado es complejo": "the result is complex",
    "0 incógnitas: todas las variables tienen valor (para comprobar una igualdad usa ==)":
        "0 unknowns: every variable has a value (to check an equality use ==)",
    "{} incógnitas ({}): es un sistema: escribe sus ecuaciones y pulsa Ctrl+R":
        "{} unknowns ({}): this is a system: write its equations and press Ctrl+R",
    "{} lleva dos unidades distintas: {}": "{} has two different units: {}",
    "despejada {}": "solved for {}",
    "Ninguna solución de {} está dentro de sus límites": "No solution for {} is within its limits",
    "{} (scipy, desde {} = {:g} en SI)": "{} (scipy, from {} = {:g} in SI)",
    "{} soluciones: {}; se asigna {}": "{} solutions: {}; {} is assigned",
    "{} sale en {} y [{}] no es compatible": "{} comes out in {} and [{}] is not compatible",
    "las unidades no cuadran: {} frente a {}": "the units do not match: {} versus {}",
    "Línea {}: {}": "Line {}: {}",
    "sobran ecuaciones (líneas {})": "too many equations (lines {})",
    "faltan ecuaciones para {}": "missing equations for {}",
    "1 ecuación": "1 equation",
    "{} ecuaciones": "{} equations",
    "{} y {}: {}": "{} and {}: {}",
    ". Da un valor inicial con su unidad, por ejemplo {} ~ 300 [C]":
        ". Give an initial value with its unit, for example {} ~ 300 [C]",
    "no se puede evaluar en el punto inicial: {}{}":
        "it cannot be evaluated at the starting point: {}{}",
    "no se puede deducir la unidad de {}: pégasela ({} [m]) o dale un valor inicial con unidad "
    "({} ~ 1 [m])":
        "the unit of {} cannot be deduced: attach it ({} [m]) or give it an initial value with "
        "a unit ({} ~ 1 [m])",
    "las unidades no cuadran: el lado izquierdo da {} y el derecho {}":
        "the units do not match: the left side gives {} and the right side {}",
    "scipy least_squares, con límites": "scipy least_squares, with limits",
    "El bloque {{{}}} (líneas {}) no converge (residuo {:.2g}). Prueba con valores iniciales: "
    "{} ~ …":
        "The block {{{}}} (lines {}) does not converge (residual {:.2g}). Try initial values: "
        "{} ~ …",
    " · complejo": " · complex",
    "{} lleva dos unidades distintas": "{} has two different units",
    "{} tiene valor inicial o límites, pero no es una incógnita":
        "{} has an initial value or limits, but it is not an unknown",
    "Bloque {{{}}}: {}": "Block {{{}}}: {}",

    # --- sweep.py ---
    "Escribe barrido(variable, desde, hasta, resultados): barrido(P_alta, 10 [bar], 100 [bar], "
    "eta)":
        "Write sweep(variable, from, to, results): sweep(P_high, 10 [bar], 100 [bar], eta)",
    "Solo se puede barrer un dato de la hoja, con una línea como «P = 30 [bar]», y {} no lo es":
        'You can only sweep an input of the sheet, on a line like "P = 30 [bar]", and {} is not '
        "one",
    "{} no es un número real: pide uno, como e1.h o abs(Z)":
        "{} is not a real number: ask for one, such as e1.h or abs(Z)",
    "Las unidades de «desde» y «hasta» no cuadran con las de {} en la hoja":
        'The units of "from" and "to" do not match those of {} in the sheet',
    "n es el número de puntos: un entero entre 2 y {}":
        "n is the number of points: an integer between 2 and {}",
    "barrido no admite «{}»: las opciones son n=20 y file='tabla.csv'":
        "sweep does not accept \"{}\": the options are n=20 and file='table.csv'",
    "«desde» o «hasta»": '"from" or "to"',
    "Ningún punto tiene solución. {}": "No point has a solution. {}",

    # --- menu.py ---
    "Complejos": "Complex numbers",
    "Gráficas": "Plots",
    "Unidades": "Units",
    "g.pdf, g.svg o g.png": "g.pdf, g.svg or g.png",
    "7075, titanio…": "7075, titanium…",
    "espesor: 10 [mm]": "thickness: 10 [mm]",
    "A, B, S o media": "A, B, S or mean",
    "L, LT o ST; 1 o 2 en compuestos": "L, LT or ST; 1 or 2 in composites",
    "del ensayo: 82 [C]": "test temperature: 82 [C]",
    "True: probeta con humedad": "True: specimen with moisture",
    "cuántos": "how many",
    "'7075-T651' o m1": "'7075-T651' or m1",
    "Fe, hierro o 26": "Fe, iron or 26",
    "True para BibTeX": "True for BibTeX",
    "la variable, si no es x": "the variable, if it is not x",
    "grados de libertad": "degrees of freedom",
    "probabilidad, de 0 a 1": "probability, from 0 to 1",
    "nivel de confianza": "confidence level",
    "nivel de significación": "significance level",
    "media": "mean",
    "desviación típica": "standard deviation",
    "paso": "step",
    "x final": "final x",
    "x inicial": "initial x",
    "límite superior": "upper limit",
    "two-sided, less o greater": "two-sided, less or greater",
    "caudal: 1 [kg/s]": "flow rate: 1 [kg/s]",
    "un estado: a1": "a state: a1",
    "un estado: a2": "a state: a2",
    "Falta el valor de {}": "The value of {} is missing",

    # --- modules/calculus.py ---
    "Cálculo": "Calculus",
    "Da un valor numérico a {}: solo puede quedar la variable {}":
        "Give {} a numerical value: only the variable {} can be left",
    "Primitiva ∫ f dx (sin la constante C)": "Antiderivative ∫ f dx (without the constant C)",
    "SymPy no encuentra una primitiva elemental; para un valor numérico usa la integral definida":
        "SymPy finds no elementary antiderivative; for a numerical value use the definite "
        "integral",
    "Integral definida o impropia de a a b (numérica con quad si no hay primitiva)":
        "Definite or improper integral from a to b (numerical with quad if there is no "
        "antiderivative)",
    "SymPy no encuentra primitiva: resultado numérico con quad":
        "SymPy finds no antiderivative: numerical result with quad",
    " (quad avisa de que puede no converger)": " (quad warns that it may not converge)",
    "Derivada n-ésima d^n f / dx^n": "nth derivative d^n f / dx^n",
    "El orden de la derivada tiene que ser un entero ≥ 1":
        "The order of the derivative must be an integer ≥ 1",
    'Límite de f cuando x → point (side "+" o "-" para los laterales)':
        'Limit of f as x → point (side "+" or "-" for one-sided limits)',
    'El lado tiene que ser "+", "-" o "+-" (los dos)': 'The side must be "+", "-" or "+-" (both)',
    'Los límites laterales no coinciden: {} por la izquierda y {} por la derecha. Usa side="-" '
    'o side="+"':
        "The one-sided limits do not match: {} from the left and {} from the right. Use "
        'side="-" or side="+"',
    "Con una lista de valores da solo su paso h (y a, la primera x)":
        "With a list of values give only its step h (and a, the first x)",
    "Con una lista de valores hace falta su paso h": "A list of values needs its step h",
    "Hacen falta al menos dos valores": "At least two values are needed",
    "Falta el extremo b": "The end point b is missing",
    "Los extremos tienen que ser finitos y distintos":
        "The end points must be finite and different",
    "Da el número de intervalos n o el paso h (uno de los dos)":
        "Give the number of intervals n or the step h (one of the two)",
    "El paso h = {} no divide [{}, {}] en partes iguales":
        "The step h = {} does not divide [{}, {}] into equal parts",
    "El número de intervalos n tiene que ser un entero ≥ 1":
        "The number of intervals n must be an integer ≥ 1",
    "{} valores = {} intervalos": "{} values = {} intervals",
    "Simpson 1/3 necesita un número par de intervalos ({})":
        "Simpson 1/3 needs an even number of intervals ({})",
    "Simpson 3/8 necesita un número de intervalos múltiplo de 3 ({})":
        "Simpson 3/8 needs a number of intervals that is a multiple of 3 ({})",
    "Trapecios con su tabla: f con a, b y n (o h), o una lista de valores con su paso h":
        "Trapezoidal rule with its table: f with a, b and n (or h), or a list of values with "
        "its step h",
    "Trapecios": "Trapezoidal rule",
    "Simpson 1/3 con su tabla (n par): f con a, b y n (o h), o valores con su paso h":
        "Simpson 1/3 with its table (even n): f with a, b and n (or h), or values with their "
        "step h",
    "Simpson 3/8 con su tabla (n múltiplo de 3): f con a, b y n (o h), o valores con h":
        "Simpson 3/8 with its table (n a multiple of 3): f with a, b and n (or h), or values "
        "with h",

    # --- modules/calculus_format.py ---
    "No tiene valor: la integral no converge en ese intervalo":
        "It has no value: the integral does not converge on that interval",
    "∫ {} d{} de {} a {}": "∫ {} d{} from {} to {}",
    "{}  (la integral diverge)": "{}  (the integral diverges)",
    "≈ {}  (error estimado de quad: {})": "≈ {}  (error estimated by quad: {})",
    "Aviso: {}": "Warning: {}",
    "producto": "product",
    "Σ = {}   resultado = {} · Σ = {}": "Σ = {}   result = {} · Σ = {}",
    "Sin función: no hay valor de referencia": "Without a function: there is no reference value",

    # --- modules/elements.py ---
    "Química": "Chemistry",
    "Masa atómica": "Atomic mass",
    "Ionización": "Ionization",
    "Lo demás": "Everything else",
    "Propiedades de un elemento por su símbolo, nombre o número atómico (Fe, hierro, 26)":
        "Properties of an element by its symbol, name or atomic number (Fe, iron, 26)",
    "No hay ningún elemento «{}». Ejemplos: Fe, hierro, 26":
        'There is no element "{}". Examples: Fe, iron, 26',

    # --- modules/elements_format.py ---
    "bloque f (sin grupo)": "f-block (no group)",
    "[{}] (radiactivo, sin masa estándar)": "[{}] (radioactive, no standard mass)",
    "{}, bloque {}": "{}, {}-block",
    "Número atómico": "Atomic number",
    "Grupo": "Group",
    "Periodo": "Period",
    "Tipo": "Type",
    "Estado a 25 °C": "State at 25 °C",
    "Configuración": "Configuration",
    "Estados de oxidación": "Oxidation states",
    "Electronegatividad": "Electronegativity",
    "Radio de Van der Waals": "Van der Waals radius",
    "Energía de ionización": "Ionization energy",
    "Afinidad electrónica": "Electron affinity",
    "Punto de fusión": "Melting point",
    "Punto de ebullición": "Boiling point",
    "Densidad": "Density",
    "Descubrimiento": "Discovery",
    "Fuente ({}): {}": "Source ({}): {}",

    # --- modules/ideal_gas.py ---
    "Gas ideal": "Ideal gas",
    "Estado de un gas ideal (cp variable) a partir de dos propiedades: T, P, h, s, u, v o rho":
        "State of an ideal gas (variable cp) from two properties: T, P, h, s, u, v or rho",
    "La temperatura se sale del rango de {}: de {} a {} °C":
        "The temperature is out of range for {}: from {} to {} °C",
    "Un gas ideal no tiene título x: usa estado(...)":
        "An ideal gas has no quality x: use state(...)",
    "El gas ideal no admite mezclas aproximadas como {}":
        "The ideal gas does not accept approximate mixtures such as {}",
    "En un gas ideal, T, h y u dependen unas de otras: da solo una de las tres, y además P, v, "
    "rho o s":
        "In an ideal gas, T, h and u depend on each other: give only one of the three, plus P, v, "
        "rho or s",
    "el fluido real es líquido en estas condiciones: el modelo de gas ideal no vale":
        "the real fluid is liquid under these conditions: the ideal-gas model does not apply",

    # --- modules/ideal_gas_format.py ---
    "{} · gas ideal · referencia {}": "{} · ideal gas · reference {}",
    "h, u y s dependen de la referencia: compara diferencias, no valores sueltos":
        "h, u and s depend on the reference: compare differences, not single values",

    # --- modules/materials.py ---
    "Materiales": "Materials",
    "M. F. Ashby, Materials Selection in Mechanical Design, 6.ª ed.":
        "M. F. Ashby, Materials Selection in Mechanical Design, 6th ed.",
    "Tirante rígido y ligero": "Light, stiff tie",
    "Viga rígida y ligera": "Light, stiff beam",
    "Panel rígido y ligero": "Light, stiff panel",
    "Tirante resistente y ligero": "Light, strong tie",
    "Viga resistente y ligera": "Light, strong beam",
    "Panel resistente y ligero": "Light, strong panel",
    "Muelle de poco volumen": "Low-volume spring",
    "Muelle ligero": "Light spring",
    "{}, línea {}: «{}» no es un número (columna {})":
        '{}, line {}: "{}" is not a number (column {})',
    "{}, línea {}: falta el nombre (columna alloy)":
        "{}, line {}: the name is missing (column alloy)",
    "{}, línea {}: falta la fuente del dato (columna source)":
        "{}, line {}: the source of the data is missing (column source)",
    "No entiendo la fórmula «{}». Ejemplos: E^0.5/rho, rho<3000 and Sy>300":
        'The formula "{}" is not understood. Examples: E^0.5/rho, rho<3000 and Sy>300',
    "No conozco la propiedad «{}». Hay: {}": 'Unknown property "{}". Available: {}',
    "En la fórmula solo valen + - * / ^, comparaciones, and y or":
        "The formula only accepts + - * / ^, comparisons, and and or",
    "La fórmula mezcla textos y números. Los textos van entre comillas: family=='Titanio'":
        "The formula mixes text and numbers. Text goes in quotes: family=='Titanium'",
    "El filtro «{}» no compara nada. Ejemplo: rho<3000":
        'The filter "{}" compares nothing. Example: rho<3000',
    "Ningún material cumple lo que pides": "No material meets what you ask for",
    "Ningún material cumple lo que pides. A {} no se les puede comprobar: su fuente no da algún "
    "dato del filtro":
        "No material meets what you ask for. {} cannot be checked: their source is missing some "
        "value of the filter",
    "Sin ensayos a esa temperatura. Hay a: {} °C":
        "No tests at that temperature. There are at: {} °C",
    "Ese material no tiene ensayos a otras temperaturas":
        "That material has no tests at other temperatures",
    "Materiales que cumplen un nombre o un filtro (rho<3000 and Sy>300)":
        "Materials that match a name or a filter (rho<3000 and Sy>300)",
    "Ficha de un material: propiedades con unidades y su referencia":
        "Data sheet of a material: properties with units and their reference",
    "No encuentro «{}». Con buscar_material('{}') ves los nombres parecidos":
        "\"{}\" was not found. find_material('{}') shows the similar names",
    "«{}» no tiene datos con esa forma, espesor, base, dirección o humedad":
        '"{}" has no data with that form, thickness, basis, direction or moisture',
    "Ranking de materiales por un índice de Ashby, de mayor a menor (E^0.5/rho)":
        "Ranking of materials by an Ashby index, from highest to lowest (E^0.5/rho)",
    "top debe ser al menos 1": "top must be at least 1",
    "«{}» no es un índice. Ejemplo: E^0.5/rho": '"{}" is not an index. Example: E^0.5/rho',
    "Ningún material cumple lo que pides y tiene esos datos":
        "No material meets what you ask for and has those values",
    "Índices de Ashby habituales para el mínimo peso o volumen":
        "Usual Ashby indices for minimum weight or volume",
    "Alargamiento [%]": "Elongation [%]",
    'Diagrama de Ashby por familias (E-rho), con la recta de un índice; file="g.pdf" lo exporta':
        'Ashby diagram by families (E-rho), with the line of an index; file="g.pdf" exports it',
    "No conozco el diagrama «{}». Ejemplos: E-rho, Sy-rho, Sy-E (propiedades: {})":
        'Unknown diagram "{}". Examples: E-rho, Sy-rho, Sy-E (properties: {})',
    "Otros": "Others",
    "{} fuentes": "{} sources",
    "Fuente: {}": "Source: {}",
    "El índice «{}» tiene que usar las propiedades del diagrama: {} y {}":
        'The index "{}" must use the properties of the diagram: {} and {}',
    "El índice «{}» no es un producto de potencias: no es una recta en el diagrama":
        'The index "{}" is not a product of powers: it is not a line in the diagram',
    "Los demás": "The rest",
    "Cumplen el filtro": "Pass the filter",
    "W. Ramberg y W. R. Osgood, Description of Stress-Strain Curves by Three Parameters, NACA "
    "TN-902, 1943":
        "W. Ramberg and W. R. Osgood, Description of Stress-Strain Curves by Three Parameters, "
        "NACA TN-902, 1943",
    'Curva de tensión-deformación aproximada de un material; file="g.pdf" la exporta':
        'Approximate stress-strain curve of a material; file="g.pdf" exports it',
    "«{}» no tiene los datos de la curva (E y resistencia)":
        '"{}" does not have the data for the curve (E and strength)',
    "lineal hasta la rotura, a flexión": "linear up to fracture, in bending",
    "lineal hasta la rotura": "linear up to fracture",
    "solo el tramo elástico": "only the elastic range",
    ", el de {}": ", el from {}",
    "aproximada (Ramberg-Osgood{})": "approximate (Ramberg-Osgood{})",
    "Referencia de los datos de un material, para la bibliografía (o en BibTeX)":
        "Reference of the data of a material, for the bibliography (or in BibTeX)",
    "tabla {}": "table {}",
    "pág. {}": "p. {}",

    # --- modules/materials_format.py ---
    "Módulo elástico E": "Young's modulus E",
    "Módulo de cortante G": "Shear modulus G",
    "Coef. de Poisson ν": "Poisson's ratio ν",
    "Densidad ρ": "Density ρ",
    "Límite elástico Sy": "Yield strength Sy",
    "Rotura Su": "Ultimate strength Su",
    "Límite el. a compresión Sc": "Compressive yield Sc",
    "Rotura a cortante Ss": "Ultimate shear strength Ss",
    "Rotura a compresión Scu": "Ultimate compressive strength Scu",
    "Cortante interlaminar ILSS": "Interlaminar shear strength ILSS",
    "Tenacidad a la fractura KIC": "Fracture toughness KIC",
    "Alargamiento el": "Elongation el",
    "Resistencia a flexión Su": "Flexural strength Su",
    "1: la de la fibra (en un tejido, la urdimbre)":
        "1: the fiber direction (in a fabric, the warp)",
    "2: transversal a la fibra (en un tejido, la trama)":
        "2: transverse to the fiber (in a fabric, the weft)",
    "muy mala": "very poor",
    "mala": "poor",
    "regular": "fair",
    "buena": "good",
    "excelente": "excellent",
    "inerte": "inert",
    "resistencia baja": "low resistance",
    "resistencia media": "medium resistance",
    "resistencia alta": "high resistance",
    "En agua de mar": "In seawater",
    "En agua dulce": "In fresh water",
    "Agrietamiento en agua salada": "Cracking in salt water",
    "La corrosión es una valoración orientativa: depende también del oxígeno, la velocidad y la "
    "temperatura del agua y de los metales en contacto.":
        "The corrosion rating is a guideline: it also depends on the oxygen, speed and "
        "temperature of the water and on the metals in contact.",
    "A: lo supera el 99 % de la población, con un 95 % de confianza":
        "A: 99 % of the population exceeds it, with 95 % confidence",
    "B: lo supera el 90 % de la población, con un 95 % de confianza":
        "B: 90 % of the population exceeds it, with 95 % confidence",
    "S: mínimo de la especificación": "S: specification minimum",
    "media de los ensayos, no un mínimo de diseño": "mean of the tests, not a design minimum",
    "Son mínimos de diseño, no valores típicos.": "These are design minimums, not typical values.",
    "El MIL-HDBK-5J ya no está en vigor (lo sustituye el MMPDS): no vale para certificar.":
        "MIL-HDBK-5J is no longer in force (MMPDS replaces it): it is not valid for "
        "certification.",
    "⚠ El ranking mezcla mínimos de diseño con otros tipos de valor: no son comparables.":
        "⚠ The ranking mixes design minimums with other kinds of value: they are not comparable.",
    "Es la variante de menor Sy de las {} que hay; acota con form, t, basis o direction.":
        "This is the variant with the lowest Sy of the {} available; narrow it down with form, "
        "t, basis or direction.",
    "Los compuestos son ensayos de una lámina, en la dirección de la fibra, a temperatura "
    "ambiente y sin humedad si no se pide otra cosa. Un laminado real rinde menos.":
        "Composites are tests of a lamina, in the fiber direction, at room temperature and "
        "without moisture unless you ask otherwise. A real laminate performs worse.",
    "El MIL-HDBK-17-2F es de 2002 y muchos ensayos son de pocas probetas (Screening): no vale "
    "para certificar. Le sigue el CMH-17.":
        "MIL-HDBK-17-2F is from 2002 and many tests have few specimens (Screening): it is not "
        "valid for certification. CMH-17 follows it.",
    "En las cerámicas, Su es la resistencia a flexión, no a tracción. Son valores típicos, no "
    "mínimos: cambian con la porosidad, el grano y el proceso.":
        "In ceramics, Su is the flexural strength, not the tensile one. These are typical "
        "values, not minimums: they change with porosity, grain and process.",
    "Compresión perpendicular Sc": "Compression perpendicular Sc",
    "1: paralela a la fibra": "1: parallel to the grain",
    "2: perpendicular a la fibra": "2: perpendicular to the grain",
    "Las maderas son medias de probetas pequeñas, sin nudos ni defectos: una pieza real "
    "aguanta menos y se calcula con las tablas de su clase resistente. Su es a flexión y E no "
    "corrige la flecha por cortante (con ella, sube un 10 %).":
        "Woods are means of small specimens without knots or defects: a real piece takes less and "
        "is designed with the tables of its strength class. Su is in flexure and E is not corrected "
        "for shear deflection (with it, it rises by 10 %).",
    "Hay {} datos que encajan; acota con form (origen), direction o wet (en verde).":
        "{} sets of data match; narrow it down with form (origin), direction or wet (green).",
    "en verde": "green",
    "seca": "dry",
    "Origen": "Origin",
    "en verde, recién cortada": "green, freshly cut",
    "seca, al 12 % si no se dice otra": "dry, at 12 % unless stated otherwise",
    "Resistencia a tracción Su": "Tensile strength Su",
    "Sin curva: la fuente de «{}» no da el límite elástico":
        'No curve: the source of "{}" does not give the yield strength',
    "De los plásticos comunes el manual da rangos: el valor es el punto medio, calculado, y en la "
    "ficha va el rango entre paréntesis. Su es la resistencia a tracción, que puede ser la del "
    "límite elástico o la de rotura.":
        "For common plastics the handbook gives ranges: the value is the midpoint, calculated, and "
        "the card shows the range in brackets. Su is the tensile strength, which can be at yield "
        "or at break.",
    "El MIL-HDBK-700A es de 1975 y no dice de dónde salen sus valores: sirven para comparar y "
    "preseleccionar; para calcular, usa la hoja técnica del fabricante.":
        "MIL-HDBK-700A is from 1975 and does not say where its values come from: they are good for "
        "comparing and shortlisting; for calculations, use the manufacturer's data sheet.",
    "De las maderas no hay curva: a flexión dejan de ser lineales antes de romperse y el manual "
    "no da ese tramo":
        "There is no curve for woods: in flexure they stop being linear before breaking and the "
        "handbook does not give that part",
    "Hay {} materiales que encajan con ese nombre; escribe el nombre completo.":
        "{} materials match that name; write the full name.",
    "Los datos de los plásticos son típicos y salen casi todos de catálogos de fabricantes: "
    "cambian con el grado, el proceso, la temperatura y la velocidad de carga. Bajo carga "
    "mantenida, el plástico cede con el tiempo.":
        "The data of plastics are typical and come mostly from product literature: they change with "
        "the grade, the process, the temperature and the loading rate. Under sustained load, "
        "plastic creeps with time.",
    "Hay {} ensayos que encajan; acota con direction, temp, wet o basis.":
        "{} tests match; narrow it down with direction, temp, wet or basis.",
    "Otros {} materiales no se pueden comprobar: su fuente no da algún dato del filtro.":
        "Another {} materials cannot be checked: their source is missing some value of the "
        "filter.",
    "Ensayos: {}": "Tests: {}",
    "hasta {} mm": "up to {} mm",
    "desde {} mm": "from {} mm",
    "dirección {}": "direction {}",
    "con humedad": "with moisture",
    "base {}": "{} basis",
    "Familia": "Family",
    "Fibra y matriz": "Fiber and matrix",
    "Forma": "Form",
    "Espesor": "Thickness",
    "Detalle": "Detail",
    "Especificación": "Specification",
    "Dirección": "Direction",
    "Temperatura": "Temperature",
    "Humedad": "Moisture",
    "probeta con humedad": "specimen with moisture",
    "probeta sin acondicionar": "specimen not conditioned",
    "Base": "Basis",
    "según tratamiento y resistencia": "depends on temper and strength",
    "{}: {}. Fuente: {}": "{}: {}. Source: {}",
    "{}: 1.º {} ({})": "{}: 1st {} ({})",
    "Material": "Material",
    "Tabla · página": "Table · page",
    "{} de {} materiales; de cada uno, su variante más desfavorable. E y G en GPa, resistencias "
    "en MPa y ρ en kg/m³.":
        "{} of {} materials; for each one, its least favorable variant. E and G in GPa, "
        "strengths in MPa and ρ in kg/m³.",
    "{} materiales": "{} materials",
    "… y {} más: acota con un nombre o un filtro.":
        "… and {} more: narrow it down with a name or a filter.",
    "Índice": "Index",
    "Para": "For",
    "{} índices": "{} indices",

    # --- modules/naval.py ---
    "Naval": "Naval",
    "Primero calcula H = hidrostaticas(...) y pásale H a estabilidad":
        "First calculate H = hydrostatics(...) and pass H to stability",
    "El calado debe coincidir con una flotación de la cartilla: {} m":
        "The draft must match a waterline of the table of offsets: {} m",
    "La escora debe estar entre −90° y 90°": "The heel must be between −90° and 90°",
    "{}: debe ser una fila o una columna, no una matriz":
        "{}: it must be a row or a column, not a matrix",
    "{}: deben ser números en metros (sin unidades)":
        "{}: they must be numbers in meters (without units)",
    "{}: no puede haber valores negativos": "{}: there cannot be negative values",
    "La cartilla tiene que ser una matriz de al menos 2 × 2 (filas = cuadernas, columnas = "
    "flotaciones)":
        "The table of offsets must be a matrix of at least 2 × 2 (rows = stations, columns = "
        "waterlines)",
    "Cuaderna {}": "Station {}",
    "Regla desconocida «{}». Usa simpson, simpson38 o trapecios":
        'Unknown rule "{}". Use simpson, simpson38 or trapezoid',
    "Flotación: área, centro de flotación XF e inercias con las semimangas de cada cuaderna":
        "Waterplane: area, center of flotation XF and inertias from the half-breadths at each "
        "station",
    "Semimangas": "Half-breadths",
    "Flotación": "Waterplane",
    "El área de la flotación es cero: revisa las semimangas":
        "The waterplane area is zero: check the half-breadths",
    "Volumen de carena y LCB con las áreas de las cuadernas (curva de áreas)":
        "Displaced volume and LCB from the station areas (sectional area curve)",
    "Áreas de las cuadernas": "Station areas",
    "Cuadernas": "Stations",
    "El volumen es cero: revisa las áreas": "The volume is zero: check the areas",
    "Volumen de carena y KB con las áreas de las flotaciones desde la quilla":
        "Displaced volume and KB from the waterplane areas, starting at the keel",
    "Áreas de las flotaciones": "Waterplane areas",
    "Flotaciones": "Waterplanes",
    "Hidrostáticas con la cartilla de semimangas (filas = cuadernas, columnas = flotaciones)":
        "Hydrostatics from the table of offsets (rows = stations, columns = waterlines)",
    "Flotación {}": "Waterline {}",
    "Estabilidad inicial con el KG: GM, brazo GZ y momento adrizante para una escora en grados":
        "Initial stability from KG: GM, righting arm GZ and righting moment for a heel in "
        "degrees",
    "Calado": "Draft",
    "Primero calcula G = curva_gz(...) y pásale G a diagrama_gz":
        "First calculate G = gz_curve(...) and pass G to gz_diagram",
    "El calado debe estar entre 0 y {} m, la última flotación de la cartilla: por encima del "
    "calado hacen falta semimangas hasta la cubierta":
        "The draft must be between 0 and {} m, the last waterline of the table of offsets: "
        "half-breadths are needed above the draft, up to the deck",
    "Código IS 2008 de la OMI, resolución MSC.267(85), parte A, 2.2":
        "IMO 2008 IS Code, resolution MSC.267(85), part A, 2.2",
    "Curva GZ de 0° a 90° con la cartilla hasta la cubierta, el calado T y el KG":
        "GZ curve from 0° to 90° from the table of offsets up to the deck, the draft T and KG",
    "El volumen es cero: revisa la cartilla y el calado":
        "The volume is zero: check the table of offsets and the draft",
    "Área de 0° a 30°": "Area from 0° to 30°",
    "Área de 0° a 40°": "Area from 0° to 40°",
    "Área de 30° a 40°": "Area from 30° to 40°",
    "GZ máximo a 30° o más": "Maximum GZ at 30° or more",
    "Escora del GZ máximo": "Heel at maximum GZ",
    "GM inicial": "Initial GM",
    'Gráfica de la curva GZ con su máximo y su anulación; file="gz.pdf" la exporta':
        'Plot of the GZ curve with its maximum and its vanishing angle; file="gz.pdf" exports it',
    "GZ máx.": "max. GZ",
    "anulación": "vanishing",

    # --- modules/naval_format.py ---
    "XF = Σf(M) / Σf(A) = {} desde popa ({} desde la maestra, + hacia proa)":
        "XF = Σf(M) / Σf(A) = {} from aft ({} from midship, + towards the bow)",
    "I_L popa = 2 · {} · Σf(I) = {}": "I_L aft = 2 · {} · Σf(I) = {}",
    "I_L maestra = {}": "I_L midship = {}",
    "I_L F = I_L popa − A_F · XF² = {}": "I_L F = I_L aft − A_F · XF² = {}",
    "LCB = Σx·f(V) / Σf(V) = {} desde popa ({} desde la maestra, + hacia proa)":
        "LCB = Σx·f(V) / Σf(V) = {} from aft ({} from midship, + towards the bow)",
    "Calado T": "Draft T",
    "Volumen de carena ∇": "Displaced volume ∇",
    "Desplazamiento Δ = ρ·∇ (ρ = {})": "Displacement Δ = ρ·∇ (ρ = {})",
    "LCB desde popa": "LCB from aft",
    "{}  ({} maestra)": "{}  ({} midship)",
    "Área de flotación A_F": "Waterplane area A_F",
    "XF desde popa": "XF from aft",
    "I_L respecto a F": "I_L about F",
    "Áreas de las cuadernas (2·∫y dz)": "Station areas (2·∫y dz)",
    "Áreas de las flotaciones (2·∫y dx)": "Waterplane areas (2·∫y dx)",
    "estable": "stable",
    "inestable": "unstable",
    "indiferente": "neutral",
    "Aviso: GZ = GM·sen φ solo vale para escoras pequeñas (hasta {}°)":
        "Warning: GZ = GM·sin φ only holds for small heel angles (up to {}°)",
    "Escora φ (+ a estribor)": "Heel φ (+ to starboard)",
    "Aviso: a {} el agua llega al borde de la última flotación de la cartilla. Desde ahí la curva "
    "solo vale si esa flotación es la cubierta.":
        "Warning: at {} the water reaches the edge of the last waterline of the table of offsets. "
        "From there on, the curve only holds if that waterline is the deck.",
    "Aviso: Sextant no conoce el ángulo de inundación. Si es menor de 40°, las áreas hasta 40° se "
    "cuentan solo hasta él, y lo que aquí cumple puede no cumplir.":
        "Warning: Sextant does not know the down-flooding angle. If it is below 40°, the areas up "
        "to 40° only count up to it, and what passes here may not pass.",
    "Los criterios son los generales. Aquí no entran las superficies libres (van en el KG) ni el "
    "criterio meteorológico.":
        "These are the general criteria. Free surfaces (they go in KG) and the weather criterion "
        "are not included here.",
    "no se anula antes de 90°": "does not vanish before 90°",
    "GM = {}, sin brazo adrizante entre 0° y 90°": "GM = {}, no righting arm between 0° and 90°",
    "GZ máx. = {} a {}, anulación: {}, GM = {}": "max. GZ = {} at {}, vanishing: {}, GM = {}",
    "Desplazamiento Δ": "Displacement Δ",
    "Escora de equilibrio (GM < 0)": "Angle of loll (GM < 0)",
    "GZ máximo": "Maximum GZ",
    "Ángulo de anulación": "Angle of vanishing stability",
    "Área hasta la anulación": "Area up to the vanishing angle",
    "Criterio de la OMI": "IMO criterion",
    "mínimo": "minimum",
    "cumple": "met",
    "NO cumple": "NOT met",
    "GZ = GM_T·sen φ": "GZ = GM_T·sin φ",
    "Momento adrizante = Δ·GZ": "Righting moment = Δ·GZ",

    # --- modules/odes.py ---
    "EDOs": "ODEs",
    "No se entiende «{}»: {}": '"{}" is not understood: {}',
    "Condición no válida: «{}». Escribe, por ejemplo, y(0)=1 o y'(0)=0":
        "Invalid condition: \"{}\". Write, for example, y(0)=1 or y'(0)=0",
    "Solución exacta con dsolve: \"y'' + 4*y = 0\", condiciones \"y(0)=1, y'(0)=0\"":
        "Exact solution with dsolve: \"y'' + 4*y = 0\", conditions \"y(0)=1, y'(0)=0\"",
    "SymPy no sabe resolver esta EDO de forma exacta: prueba con un método numérico":
        "SymPy cannot solve this ODE exactly: try a numerical method",
    "f solo puede depender de y y de una variable más (aparecen {})":
        "f can only depend on y and one more variable (found {})",
    "Hace falta h > 0 y xf > x0": "h > 0 and xf > x0 are needed",
    "exacta": "exact",
    "Euler implícito no converge en el paso {}: {}":
        "Implicit Euler does not converge at step {}: {}",
    "Euler explícito: yₙ₊₁ = yₙ + h·f(xₙ, yₙ), con su tabla de pasos":
        "Explicit Euler: yₙ₊₁ = yₙ + h·f(xₙ, yₙ), with its table of steps",
    "Euler explícito": "Explicit Euler",
    "Euler implícito: yₙ₊₁ = yₙ + h·f(xₙ₊₁, yₙ₊₁), resuelto en cada paso":
        "Implicit Euler: yₙ₊₁ = yₙ + h·f(xₙ₊₁, yₙ₊₁), solved at each step",
    "Euler implícito": "Implicit Euler",
    "Heun: media de las pendientes al principio y al final del paso":
        "Heun: average of the slopes at the start and the end of the step",
    "Punto medio (RK2): pendiente en la mitad del paso":
        "Midpoint (RK2): slope at the middle of the step",
    "Punto medio": "Midpoint",
    "Runge-Kutta de orden 4, con k₁…k₄ en cada paso":
        "4th-order Runge-Kutta, with k₁…k₄ at each step",
    "Escribe las ecuaciones: \"y' = z, z' = -4*y\" o \"y'' + 4*y = 0\"":
        "Write the equations: \"y' = z, z' = -4*y\" or \"y'' + 4*y = 0\"",
    "En un sistema, cada ecuación es de primer orden y empieza por la derivada: y' = z, z' = "
    "-4*y":
        "In a system, every equation is first order and starts with the derivative: y' = z, z' "
        "= -4*y",
    "Hay una incógnita repetida a la izquierda": "There is a repeated unknown on the left side",
    "{} es la variable independiente: no puede ser una incógnita":
        "{} is the independent variable: it cannot be an unknown",
    "En «{}» aparece {}, que no es ninguna incógnita ({}) ni {}":
        'In "{}" there is {}, which is neither an unknown ({}) nor {}',
    "No hay derivadas: escribe la EDO con y', y''…":
        "There are no derivatives: write the ODE with y', y''…",
    "No se puede despejar y{} de forma única": "y{} cannot be solved for uniquely",
    "No se puede pasar a sistema: revisa la EDO":
        "It cannot be turned into a system: check the ODE",
    "Hay {} incógnitas ({}) y {} valores iniciales":
        "There are {} unknowns ({}) and {} initial values",
    "Euler explícito para sistemas: \"y' = z, z' = -4*y\" o \"y'' + 4*y = 0\", y0 = [1, 0]":
        "Explicit Euler for systems: \"y' = z, z' = -4*y\" or \"y'' + 4*y = 0\", y0 = [1, 0]",
    "Euler implícito para sistemas, resuelto en cada paso con fsolve":
        "Implicit Euler for systems, solved at each step with fsolve",
    "RK4 para sistemas, con k₁…k₄ de cada incógnita en cada paso":
        "RK4 for systems, with k₁…k₄ of each unknown at each step",

    # --- modules/odes_format.py ---
    "{} · y' = {} · y({}) = {} · h = {} · {} pasos":
        "{} · y' = {} · y({}) = {} · h = {} · {} steps",
    "   error frente a {} = {}": "   error against {} = {}",
    "Solución exacta: y = {}": "Exact solution: y = {}",
    "Sin solución exacta (dsolve no la encuentra): se compara con solve_ivp":
        "No exact solution (dsolve does not find it): compared with solve_ivp",
    "{} · sistema de {} ecuaciones · h = {} · {} pasos":
        "{} · system of {} equations · h = {} · {} steps",
    "Paso a sistema: {}": "Turned into a system: {}",
    "Solución exacta: ": "Exact solution: ",
    "Sin solución exacta (solo se busca si el sistema es lineal de coeficientes constantes): se "
    "compara con solve_ivp":
        "No exact solution (only searched if the system is linear with constant coefficients): "
        "compared with solve_ivp",

    # --- modules/phasors.py ---
    "El ángulo va en grados o en radianes: 30, 30 [deg] o 0.52 [rad]":
        "The angle goes in degrees or radians: 30, 30 [deg] or 0.52 [rad]",
    "Binómica → polar (módulo, ángulo en grados)":
        "Rectangular → polar (magnitude, angle in degrees)",
    "Polar → binómica": "Polar → rectangular",
    "Impedancias en paralelo: 1 / (1/Z1 + 1/Z2 + ...)":
        "Impedances in parallel: 1 / (1/Z1 + 1/Z2 + ...)",
    "Hace falta al menos una impedancia": "At least one impedance is needed",
    "Resonancia: las admitancias se anulan (impedancia infinita)":
        "Resonance: the admittances cancel out (infinite impedance)",
    "Potencia compleja S = V·I* (fasores eficaces): P + jQ":
        "Complex power S = V·I* (RMS phasors): P + jQ",
    "Las n raíces n-ésimas de z": "The n nth roots of z",
    "n debe ser un entero positivo": "n must be a positive integer",

    # --- modules/plot.py ---
    "No entiendo «{}». Escribe un archivo .pdf, .svg o .png y, si quieres, el tamaño en cm y la "
    "resolución: grafica.pdf 12x6 600dpi. Con «coma» o «punto» detrás eliges los decimales":
        '"{}" is not understood. Write a .pdf, .svg or .png file and, if you want, the size in '
        "cm and the resolution: plot.pdf 12x6 600dpi. Add “comma” or “point” to choose the decimal mark",
    "El tamaño {} no vale: cada lado, entre 3 y 100 cm":
        "The size {} is not valid: each side, between 3 and 100 cm",
    "La resolución {} dpi no vale: entre 50 y 1200":
        "The resolution {} dpi is not valid: between 50 and 1200",
    "Rango no válido para {}: escribe ({}, a, b) con a < b finitos":
        "Invalid range for {}: write ({}, a, b) with finite a < b",
    "La solución tiene constantes libres ({}): da condiciones iniciales en edo()":
        "The solution has free constants ({}): give initial conditions in ode()",
    "exacta: {} = {}": "exact: {} = {}",
    "exacta: ${}$": "exact: ${}$",
    "Nada que dibujar: plot(sin(x), (x, 0, 2*pi))": "Nothing to draw: plot(sin(x), (x, 0, 2*pi))",
    "Demasiadas variables ({}): una para 2D, dos para 3D":
        "Too many variables ({}): one for 2D, two for 3D",
    "Las EDOs se dibujan en 2D: no las mezcles con superficies":
        "ODEs are drawn in 2D: do not mix them with surfaces",
    "Para exportar hace falta matplotlib y no está instalado. Reinstala Sextant con: pipx "
    "install --force sextant-eng":
        "Exporting needs matplotlib and it is not installed. Reinstall Sextant with: pipx "
        "install --force sextant-eng",

    # --- modules/plot_format.py ---
    "\nGuardada en {}": "\nSaved to {}",

    # --- modules/psychro.py ---
    "Psicro": "Psychro",
    "Psicrometría": "Psychrometrics",
    "Presión de la atmósfera estándar a una altitud (m), según ASHRAE Fundamentals":
        "Pressure of the standard atmosphere at an altitude (m), according to ASHRAE "
        "Fundamentals",
    "Esa altitud está fuera de la atmósfera estándar":
        "That altitude is outside the standard atmosphere",
    "Da la presión o la altitud, no las dos": "Give the pressure or the altitude, not both",
    "No entiendo la humedad relativa «{}»: escribe HR=50 o HR=50 [%]":
        'Relative humidity "{}" is not understood: write RH=50 or RH=50 [%]',
    "La humedad relativa va de 0 a 100 %": "Relative humidity goes from 0 to 100 %",
    "Propiedad desconocida: {}. Usa T, Twb, Tdp, HR, W, h o v":
        "Unknown property: {}. Use T, Twb, Tdp, RH, W, h or v",
    "Estado del aire húmedo con dos datos: T, Twb, Tdp, HR, W, h o v":
        "State of moist air from two values: T, Twb, Tdp, RH, W, h or v",
    "Da exactamente dos datos, por ejemplo T=25 y HR=50":
        "Give exactly two values, for example T=25 and RH=50",
    "CoolProp no admite el par {}: usa otro dato":
        "CoolProp does not accept the pair {}: use another value",
    "CoolProp no puede calcular ese estado: ¿lleva más agua de la que admite el aire (HR > 100 "
    "%)? ({})":
        "CoolProp cannot calculate that state: does it hold more water than the air can take "
        "(RH > 100 %)? ({})",
    "Ese estado tiene HR = {:.1f} %: el aire no admite tanta agua":
        "That state has RH = {:.1f} %: the air cannot take that much water",
    "El caudal va en kg/s (aire seco) o en m³/h (a la entrada)":
        "The flow rate goes in kg/s (dry air) or in m³/h (at the inlet)",
    "Balance entre dos estados: Q sensible, latente y total, agua y SHF":
        "Balance between two states: sensible, latent and total Q, water and SHF",
    "Calentamiento o enfriamiento sensible (W constante) hasta la temperatura T":
        "Sensible heating or cooling (constant W) to the temperature T",
    "Por debajo del punto de rocío condensa: usa cooling_coil":
        "Below the dew point it condenses: use coil",
    "Batería de frío con deshumidificación: punto de rocío del aparato (ADP) y factor de bypass":
        "Cooling coil with dehumidification: apparatus dew point (ADP) and bypass factor",
    "El factor de bypass va de 0 a 1": "The bypass factor goes from 0 to 1",
    "Con esa ADP y ese bypass la salida queda sobresaturada (niebla): sube la ADP o el factor "
    "de bypass":
        "With that ADP and that bypass the outlet is supersaturated (fog): raise the ADP or the "
        "bypass factor",
    "Humidificación con vapor saturado (a T_steam, 100 °C por defecto) hasta HR o W":
        "Humidification with saturated steam (at T_steam, 100 °C by default) to RH or W",
    "Da la humedad de salida: HR o W (solo una)": "Give the outlet humidity: RH or W (only one)",
    "Da la humedad de salida: HR o W": "Give the outlet humidity: RH or W",
    "Enfriamiento evaporativo (T húmeda constante) por eficiencia (0-1) o hasta una HR":
        "Evaporative cooling (constant wet bulb) by efficiency (0-1) or to an RH",
    "Da la eficiencia o la HR de salida (solo una)":
        "Give the efficiency or the outlet RH (only one)",
    "Da la eficiencia o la HR de salida": "Give the efficiency or the outlet RH",
    "La eficiencia va de 0 a 1": "The efficiency goes from 0 to 1",
    "Mezcla adiabática de dos corrientes de aire": "Adiabatic mixing of two air streams",
    "Las dos corrientes deben estar a la misma presión":
        "The two streams must be at the same pressure",
    "El factor de calor sensible va de 0 a 1": "The sensible heat factor goes from 0 to 1",
    "Aire de impulsión a T para vencer las cargas sensible Qs y latente Ql de un local":
        "Supply air at T to meet the sensible load Qs and the latent load Ql of a space",
    "La carga sensible debe ser positiva (local que hay que enfriar)":
        "The sensible load must be positive (a space that needs cooling)",
    "Con estados, la presión es la suya: no des P ni altitude":
        "With states, the pressure is theirs: do not give P or altitude",
    "Los estados están a presiones distintas ({}): el diagrama es de una sola presión":
        "The states are at different pressures ({}): the chart is for a single pressure",
    "T seca [°C]": "Dry-bulb T [°C]",
    "W [g/kg a.s.]": "W [g/kg d.a.]",
    "$W$ [g/kg aire seco]": "$W$ [g/kg dry air]",
    "Diagrama psicrométrico · P = {:.4g} kPa": "Psychrometric chart · P = {:.4g} kPa",

    # --- modules/psychro_format.py ---
    "T húmeda": "wet-bulb T",
    "T rocío": "dew-point T",
    "HR": "RH",
    "kg/kg a.s.": "kg/kg d.a.",
    "μ (grado sat.)": "μ (degree of sat.)",
    "kJ/kg a.s.": "kJ/kg d.a.",
    "m³/kg a.s.": "m³/kg d.a.",
    "kJ/kg a.s.·K": "kJ/kg d.a.·K",
    "viscosidad": "viscosity",
    "añadida": "added",
    "condensada": "condensed",
    "sin cambio": "no change",
    "ṁ aire seco = {}   V entrada = {}": "ṁ dry air = {}   V inlet = {}",
    "Q sensible = {}   Q latente = {}   Q total = {}":
        "sensible Q = {}   latent Q = {}   total Q = {}",
    "agua = {} ({})": "water = {} ({})",
    "ṁ aire seco = {}   V salida = {}   fracción de la primera corriente = {}":
        "ṁ dry air = {}   V outlet = {}   fraction of the first stream = {}",
    "SHF = {}   ṁ aire seco = {}   V impulsión = {}": "SHF = {}   ṁ dry air = {}   V supply = {}",
    "Aire húmedo\n": "Moist air\n",
    "entrada": "inlet",
    "salida": "outlet",
    "Proceso": "Process",
    "Impulsión": "Supply air",
    "Mezcla": "Mixture",

    # --- modules/stats.py ---
    "Estadística": "Statistics",
    "Los datos deben ser una fila o una columna, no una matriz":
        "The data must be a row or a column, not a matrix",
    "Los datos deben ser números (sin unidades)": "The data must be numbers (without units)",
    "Hacen falta al menos 2 datos": "At least 2 values are needed",
    "Da los datos o el resumen de la muestra (mean, s y n)":
        "Give the data or the summary of the sample (mean, s and n)",
    "n debe ser al menos 2": "n must be at least 2",
    "Da los datos o el resumen de la muestra (s y n)":
        "Give the data or the summary of the sample (s and n)",
    "{} debe estar entre 0 y 1 (no {})": "{} must be between 0 and 1 (not {})",
    "Normal: P(Z ≤ x), colas y densidad": "Normal: P(Z ≤ x), tails and density",
    "Normal estándar": "Standard normal",
    "Normal inversa: z con P(Z ≤ z) = p": "Inverse normal: z with P(Z ≤ z) = p",
    "t de Student: P(T ≤ t), colas y densidad": "Student's t: P(T ≤ t), tails and density",
    "t de Student ({:g} g.l.)": "Student's t ({:g} d.f.)",
    "t de Student inversa: t con P(T ≤ t) = p": "Inverse Student's t: t with P(T ≤ t) = p",
    "χ²: P(X ≤ x), colas y densidad": "χ²: P(X ≤ x), tails and density",
    "χ² ({:g} g.l.)": "χ² ({:g} d.f.)",
    "χ² inversa: x con P(X ≤ x) = p": "Inverse χ²: x with P(X ≤ x) = p",
    "F de Snedecor: P(F ≤ x), colas y densidad": "Snedecor's F: P(F ≤ x), tails and density",
    "F ({:g}, {:g} g.l.)": "F ({:g}, {:g} d.f.)",
    "F inversa: x con P(F ≤ x) = p": "Inverse F: x with P(F ≤ x) = p",
    "Media, desviación típica, mediana, cuartiles…":
        "Mean, standard deviation, median, quartiles…",
    "Intervalo de la media (z si se da σ; t si no)":
        "Interval for the mean (z if σ is given; t if not)",
    "Intervalo de una proporción (aproximación normal)":
        "Interval for a proportion (normal approximation)",
    "x debe estar entre 0 y n": "x must be between 0 and n",
    "n·p̂ o n·(1 − p̂) < 5: la aproximación normal no es fiable":
        "n·p̂ or n·(1 − p̂) < 5: the normal approximation is not reliable",
    "Intervalo de la varianza y de σ (χ²)": "Interval for the variance and for σ (χ²)",
    "alt debe ser 'two-sided' (≠), 'less' (<) o 'greater' (>)":
        "alt must be 'two-sided' (≠), 'less' (<) or 'greater' (>)",
    "Contraste de la media (z si se da σ; t si no)":
        "Test of the mean (z if σ is given; t if not)",
    "t con {} g.l.": "t with {} d.f.",
    "Contraste de una proporción (aproximación normal)":
        "Test of a proportion (normal approximation)",
    "Contraste de la varianza (χ²)": "Test of the variance (χ²)",
    "χ² con {} g.l.": "χ² with {} d.f.",
    "Contraste de dos medias (t; varianzas iguales o Welch)":
        "Test of two means (t; equal variances or Welch)",
    "t con {} g.l. (varianzas iguales)": "t with {} d.f. (equal variances)",
    "t con {:.4g} g.l. (Welch)": "t with {:.4g} d.f. (Welch)",
    "Contraste de dos varianzas (F = s₁²/s₂²)": "Test of two variances (F = s₁²/s₂²)",
    "F con ({}, {}) g.l.": "F with ({}, {}) d.f.",
    "Da x e y, o una matriz de dos columnas [x1 y1; x2 y2; …]":
        "Give x and y, or a two-column matrix [x1 y1; x2 y2; …]",
    "x tiene {} datos e y tiene {}: deben ser los mismos":
        "x has {} values and y has {}: they must have the same number",
    "Hacen falta al menos {} datos para este ajuste": "At least {} values are needed for this fit",
    "Recta y = m·x + b con ± error típico de m y b, r y r²":
        "Line y = m·x + b with ± standard error of m and b, r and r²",
    "lineal": "linear",
    "Polinomio de grado n: coeficientes a₀, a₁… ± error típico y r²":
        "Polynomial of degree n: coefficients a₀, a₁… ± standard error and r²",
    "El grado debe ser 1 o mayor": "The degree must be 1 or greater",
    "polinómico de grado {}": "polynomial of degree {}",
    "El ajuste {} necesita y > 0 (se toma ln y)": "The {} fit needs y > 0 (it takes ln y)",
    "El ajuste {} necesita x > 0 (se toma ln x)": "The {} fit needs x > 0 (it takes ln x)",
    "Exponencial y = a·e^(b·x), linealizando ln y = ln a + b·x":
        "Exponential y = a·e^(b·x), linearizing ln y = ln a + b·x",
    "exponencial": "exponential",
    "ajuste linealizado: recta ln y = ln a + b·x (r, r² y s son los de la recta)":
        "linearized fit: line ln y = ln a + b·x (r, r² and s are those of the line)",
    "Potencial y = a·x^b, linealizando ln y = ln a + b·ln x":
        "Power law y = a·x^b, linearizing ln y = ln a + b·ln x",
    "potencial": "power",
    "ajuste linealizado: recta ln y = ln a + b·ln x (r, r² y s son los de la recta)":
        "linearized fit: line ln y = ln a + b·ln x (r, r² and s are those of the line)",
    "Ajuste no lineal de un modelo en x: 'a*exp(-b*x) + c' (curve_fit)":
        "Nonlinear fit of a model in x: 'a*exp(-b*x) + c' (curve_fit)",
    "Modelo no válido": "Invalid model",
    "No entiendo el modelo «{}»": 'The model "{}" is not understood',
    "El modelo debe depender de x: 'a*exp(-b*x) + c'":
        "The model must depend on x: 'a*exp(-b*x) + c'",
    "El modelo no tiene parámetros que ajustar": "The model has no parameters to fit",
    "p0 debe tener {} valores ({})": "p0 must have {} values ({})",
    "curve_fit no converge: prueba otros valores iniciales con p0":
        "curve_fit does not converge: try other initial values with p0",
    "No se pueden estimar los errores: faltan datos o sobran parámetros":
        "The errors cannot be estimated: too little data or too many parameters",
    "no lineal: {}": "nonlinear: {}",
    'Gráfica de los datos y la curva ajustada; file="ajuste.pdf" la exporta':
        'Plot of the data and the fitted curve; file="fit.pdf" exports it',
    "fit_plot necesita el resultado de un ajuste (fit_linear, fit_poly…)":
        "fit_plot needs the result of a fit (fit_linear, fit_poly…)",
    "datos": "data",
    "Ajuste {} · r² = {:.5g}": "Fit: {} · r² = {:.5g}",
    "Columnas de un CSV: d.T o d.c0, d.c1… (separador , ; o tabulador)":
        "Columns of a CSV: d.T or d.c0, d.c1… (separator , ; or tab)",
    "No existe el archivo «{}»": 'The file "{}" does not exist',
    "«{}» está vacío": '"{}" is empty',
    "Fila {}, columna {}: «{}» no es un número": 'Row {}, column {}: "{}" is not a number',

    # --- modules/stats_format.py ---
    "dos colas (2·mín)": "two tails (2·min)",
    "densidad f({})": "density f({})",
    "desv. típica s": "std. deviation s",
    "varianza s²": "variance s²",
    "error típico s/√n": "standard error s/√n",
    "mínimo": "minimum",
    "mediana": "median",
    "máximo": "maximum",
    "estimación": "estimate",
    "margen": "margin",
    "valor crítico": "critical value",
    "error típico": "standard error",
    "valores críticos": "critical values",
    "{} < {} o {} > {}": "{} < {} or {} > {}",
    "se rechaza H₀": "H₀ is rejected",
    "no se rechaza H₀": "H₀ is not rejected",
    "estadístico": "statistic",
    "región crítica": "critical region",
    "p-valor": "p-value",
    "parámetro": "parameter",
    "IC {}": "CI {}",
    "Ajuste {}": "Fit: {}",
    "columna": "column",
    "también": "also",
    "cabecera": "header",
    "primeros": "first values",
    "{} columnas, {} filas · {}\n": "{} columns, {} rows · {}\n",
    "⚠ A {} le faltan celdas en las filas del archivo: {}": "⚠ {} has missing cells in these rows of the file: {}",
    "En su sitio queda nan. Los ajustes y sus gráficas usan solo las filas completas.":
        "They are left as nan. The fits and their plots use only the complete rows.",
    " y {} más": " and {} more",
    "Filas sin usar, porque les falta x o y: {}": "Rows not used, because x or y is missing: {}",
    "Falta el valor {} de la lista: para integrar no puede haber huecos":
        "Value {} of the list is missing: there can be no gaps when integrating",
    "{}: falta algún valor": "{}: a value is missing",

    # --- modules/systems.py ---
    "Sistemas": "Systems",
    "F": "R",
    "Unos elementos tienen unidad y otros no: ponla en todos":
        "Some elements have a unit and others do not: give it to all of them",
    "Todos los elementos deben medir lo mismo: hay {} y {}":
        "All the elements must measure the same quantity: there are {} and {}",
    "Una matriz en {} no se puede operar así, porque el resultado dependería del cero de la "
    "escala: escribe las temperaturas en K":
        "A matrix in {} cannot be operated on like that, because the result would depend on the "
        "zero of the scale: write the temperatures in K",
    "Sistema lineal A·x = b (numérico, admite complejos y unidades)":
        "Linear system A·x = b (numerical, accepts complex numbers and units)",
    "Sistema sin solución única (matriz singular)":
        "The system has no unique solution (singular matrix)",
    "No converge: prueba con otro punto inicial":
        "It does not converge: try another starting point",
    "{}: la matriz debe ser cuadrada (es {}×{})": "{}: the matrix must be square (it is {}×{})",
    "Gauss-Jordan paso a paso con fracciones exactas (sin b, solo reduce A)":
        "Gauss-Jordan step by step with exact fractions (without b, it only reduces A)",
    "b tiene {} elementos y A tiene {} filas": "b has {} elements and A has {} rows",
    "Determinante (exacto)": "Determinant (exact)",
    "Matriz inversa (exacta)": "Inverse matrix (exact)",
    "La matriz es singular (det = 0): no tiene inversa":
        "The matrix is singular (det = 0): it has no inverse",
    "Rango de la matriz": "Rank of the matrix",
    "Autovalores con su multiplicidad y autovectores":
        "Eigenvalues with their multiplicity and eigenvectors",

    # --- modules/systems_format.py ---
    "Unidades: A, {}; b, {}; x, {}": "Units: A, {}; b, {}; x, {}",
    "Forma escalonada reducida (rango {})": "Reduced row echelon form (rank {})",
    "Compatible indeterminado: 1 parámetro": "Consistent, infinitely many solutions: 1 parameter",
    "Compatible indeterminado: {} parámetros":
        "Consistent, infinitely many solutions: {} parameters",
    "Incompatible: sin solución": "Inconsistent: no solution",
    "Matriz ampliada [A│b]": "Augmented matrix [A│b]",
    "Matriz A": "Matrix A",
    "Ya está en forma escalonada reducida": "It is already in reduced row echelon form",
    "rango A = {}, rango [A│b] = {}, incógnitas = {}":
        "rank A = {}, rank [A│b] = {}, unknowns = {}",
    "Rangos distintos: sistema incompatible": "Different ranks: inconsistent system",
    "Rango menor que el número de incógnitas: compatible indeterminado":
        "Rank lower than the number of unknowns: consistent, infinitely many solutions",
    "Rango igual al número de incógnitas: compatible determinado":
        "Rank equal to the number of unknowns: consistent, unique solution",
    "error máximo = {}": "maximum error = {}",
    "Autovalores (exactos)": "Eigenvalues (exact)",
    "Autovalores (numéricos, numpy.linalg.eig)": "Eigenvalues (numerical, numpy.linalg.eig)",
    "autovectores": "eigenvectors",

    # --- modules/thermo.py ---
    "Termo": "Thermo",
    "Termodinámica": "Thermodynamics",
    "aproximado (reglas de mezcla)": "approximate (mixing rules)",
    "líquido comprimido": "compressed liquid",
    "vapor sobrecalentado": "superheated vapor",
    "mezcla saturada": "saturated mixture",
    "fluido supercrítico": "supercritical fluid",
    "punto crítico": "critical point",
    "CoolProp no puede calcular la mezcla {}": "CoolProp cannot calculate the blend {}",
    "Fluido desconocido: {}": "Unknown fluid: {}",
    "Agua": "Water",
    "Aire y gases": "Air and gases",
    "Refrigerantes naturales": "Natural refrigerants",
    "Refrigerantes HFO y HCFO (R1xxx)": "HFO and HCFO refrigerants (R1xxx)",
    "Refrigerantes sin cloro (HFC y PFC)": "Chlorine-free refrigerants (HFC and PFC)",
    "Refrigerantes con cloro (CFC y HCFC)": "Chlorinated refrigerants (CFC and HCFC)",
    "Mezclas (modelo propio)": "Blends (own model)",
    "Mezclas aproximadas (reglas de mezcla)": "Approximate blends (mixing rules)",
    "Hidrocarburos": "Hydrocarbons",
    "Siloxanos": "Siloxanes",
    "Otros fluidos": "Other fluids",
    "Referencia desconocida: {}. Usa ASHRAE, IIR o NBP":
        "Unknown reference state: {}. Use ASHRAE, IIR or NBP",
    "CoolProp por defecto": "CoolProp default",
    "CoolProp por defecto ({} no aplicable)": "CoolProp default ({} not applicable)",
    "Ahí el fluido está congelado: CoolProp solo calcula líquido y gas":
        "The fluid is frozen there: CoolProp only calculates liquid and gas",
    "La presión debe ser mayor que cero (es la absoluta)":
        "The pressure must be greater than zero (it is absolute)",
    "La temperatura está por debajo del cero absoluto": "The temperature is below absolute zero",
    "El volumen específico debe ser mayor que cero":
        "The specific volume must be greater than zero",
    "La densidad debe ser mayor que cero": "The density must be greater than zero",
    "Propiedad desconocida: {}. Usa T, P, h, s, u, v, rho o x":
        "Unknown property: {}. Use T, P, h, s, u, v, rho or x",
    "El título x va de 0 a 1": "The quality x goes from 0 to 1",
    "Estado de un fluido a partir de dos propiedades: T, P, h, s, u, v, rho o x":
        "State of a fluid from two properties: T, P, h, s, u, v, rho or x",
    "Da exactamente dos propiedades, por ejemplo P=10 y T=300":
        "Give exactly two properties, for example P=10 and T=300",
    "Las dos propiedades deben ser distintas (v y rho son la misma)":
        "The two properties must be different (v and rho are the same one)",
    "CoolProp no puede calcular ese estado ({})": "CoolProp cannot calculate that state ({})",
    "líquido saturado": "saturated liquid",
    "vapor saturado": "saturated vapor",
    "desconocida": "unknown",
    "Da solo la temperatura o la presión, por ejemplo P=10":
        "Give only the temperature or the pressure, for example P=10",
    "Sin saturación ahí: ¿por encima del punto crítico? ({})":
        "No saturation there: above the critical point? ({})",
    "Diagrama desconocido: {}. Usa {}": "Unknown diagram: {}. Use {}",
    "Da al menos un estado o el fluido: diagram([e1, e2], 'T-s') o diagram(fluid='agua')":
        "Give at least one state or the fluid: diagram([e1, e2], 'T-s') or "
        "diagram(fluid='water')",
    "Los estados son de fluidos distintos ({}): un diagrama es de un solo fluido":
        "The states belong to different fluids ({}): a diagram is for a single fluid",
    "Los estados usan referencias distintas ({})":
        "The states use different reference states ({})",
    "{} · {} · referencia {}": "{} · {} · reference {}",
    "{} · {} · referencia {} · con estados de gas ideal":
        "{} · {} · reference {} · with ideal-gas states",
    "Saturación por temperatura": "Saturation by temperature",
    "Saturación por presión": "Saturation by pressure",
    "Vapor sobrecalentado": "Superheated vapor",
    "Líquido comprimido": "Compressed liquid",
    "El paso debe ser positivo": "The step must be positive",
    "El final del rango debe ser mayor que el inicio":
        "The end of the range must be greater than the start",
    "Demasiadas filas ({}); el máximo es {}": "Too many rows ({}); the maximum is {}",
    "Tabla tipo Çengel: saturación por T (satT) o por P (satP), sobrecalentado o líquido "
    "comprimido":
        "Çengel-style table: saturation by T (satT) or by P (satP), superheated or compressed "
        "liquid",
    "Tipo de tabla desconocido. Usa satT, satP, sobrecalentado o liquido":
        "Unknown table type. Use satT, satP, superheated or liquid",
    "Las tablas de saturación no llevan P: el rango ya es de T o de P":
        "Saturation tables take no P: the range is already of T or P",
    "Ningún valor del rango tiene saturación (¿por encima del punto crítico?)":
        "No value in the range has saturation (above the critical point?)",
    "Da la presión de la tabla, por ejemplo P=10":
        "Give the pressure of the table, for example P=10",
    "Ninguna temperatura del rango cae en esa fase a esa presión":
        "No temperature in the range falls in that phase at that pressure",

    # --- modules/thermo_format.py ---
    "saturación": "saturation",
    "deslizamiento = {}": "glide = {}",
    "{} · {} a {} · referencia {}": "{} · {} at {} · reference {}",
    "Sin datos en: {}": "No data at: {}",

    # --- modules/units.py ---
    "«{}» es presión manométrica: escribe la absoluta en {}, sumando la atmosférica (1 atm)":
        '"{}" is a gauge pressure: write the absolute one in {}, adding the atmospheric '
        "pressure (1 atm)",
    "No entiendo el valor «{}». Ejemplos: 10, 10bar, 300 C":
        'The value "{}" is not understood. Examples: 10, 10bar, 300 C',
    "Unidad desconocida: {}": "Unknown unit: {}",
    "Valor no válido: {!r}": "Invalid value: {!r}",
    "«{}» no tiene unidades compatibles con {}": 'The units of "{}" are not compatible with {}',
    "unidad(10, 'bar') pone la unidad; si el valor ya tiene una, lo convierte":
        "unidad(10, 'bar') sets the unit; if the value already has one, it converts it",
    "«{}» lleva unidad, y ahí va un número sin ella": "“{}” has a unit, and a number with no unit goes there",
    "No se puede pasar {:~P} a {}": "{:~P} cannot be converted to {}",
    "Ese número no lleva unidad: no se puede pasar a {}": "That number has no unit: it cannot be converted to {}",
    "Factor de conversión para multiplicar, como en EES: h1*convert('kJ/kg', 'Btu/lb')":
        "Conversion factor to multiply by, as in EES: h1*convert('kJ/kg', 'Btu/lb')",
    "Las temperaturas en °C o °F no se convierten multiplicando: usa converttemp('{}', '{}', T)":
        "Temperatures in °C or °F are not converted by multiplying: use converttemp('{}', '{}', "
        "T)",
    "No se puede pasar {} a {}: miden cosas distintas":
        "{} cannot be converted to {}: they measure different things",
    "Pasa una temperatura de una escala a otra, como en EES: converttemp('C', 'F', 25)":
        "Converts a temperature between scales, as in EES: converttemp('C', 'F', 25)",
    "«{}» no es una temperatura": "“{}” is not a temperature",
    "«{}» no es una escala de temperatura: usa C, F, K o R":
        '"{}" is not a temperature scale: use C, F, K or R',
    "No entiendo «{}»: escribe un número y su unidad, como 250 MPa":
        '"{}" is not understood: write a number and its unit, such as 250 MPa',

    # --- uncertainty.py ---
    "± va solo en un dato con nombre y con números: V = 230 ± 2 [V]. Después, usa V en las "
    "demás líneas":
        "± only goes in a named value written with numbers: V = 230 ± 2 [V]. Then use V in the "
        "other lines",
    "comun(...) es la incertidumbre del aparato en una columna: V = [1.02, 2.05] ± 0.02 ± comun(0.01) [V]. "
    "Un dato suelto lleva una sola: V = 230 ± 2 [V]":
        "common(...) is the instrument's uncertainty in a column: V = [1.02, 2.05] ± 0.02 ± common(0.01) [V]. "
        "A single datum takes only one: V = 230 ± 2 [V]",
    "{} (dispersión)": "{} (scatter)",
    "este ± es el error típico de la dispersión; el que sale de propagar las barras de error es {}":
        "this ± is the standard error from the scatter; the one from propagating the error bars is {}",
    "este ± es el error típico de la dispersión: los datos no llevan ±":
        "this ± is the standard error from the scatter: the data have no ±",
    "este ± sale de propagar las barras de error: con tantos puntos como parámetros no hay error típico":
        "this ± comes from propagating the error bars: with as many points as parameters there is no standard error",
    "este ± sale solo de propagar las barras de error: para contar también la dispersión, dale antes un "
    "nombre al ajuste, como f = ajuste_lineal(I, V), y usa f.m":
        "this ± comes only from propagating the error bars: to include the scatter too, name the fit first, "
        "as in f = fit_linear(I, V), and use f.m",
    "Sin el ± de {}: depende de una incógnita, y las barras se calculan antes de resolver el sistema":
        "Without the ± of {}: it depends on an unknown, and the bars are calculated before solving the system",
    "Sin el ± de {}: depende de un ajuste que ya usa las barras, y se calculan antes que él":
        "Without the ± of {}: it depends on a fit that already uses the bars, and they are calculated before it",
    "Con tantos puntos como parámetros no hay dispersión, ni error típico":
        "With as many points as parameters there is no scatter, and no standard error",
    "En la ecuación, {} va en {} y {}, en {}": "In the equation, {} is in {} and {}, in {}",
    "{} (aparato)": "{} (instrument)",
    "La incertidumbre no puede ser negativa": "The uncertainty cannot be negative",
    "Un % de una temperatura en °C o °F no tiene sentido: escribe la incertidumbre en grados, "
    "como 25 ± 0.5 [C]":
        "A % of a temperature in °C or °F makes no sense: write the uncertainty in degrees, "
        "like 25 ± 0.5 [C]",
    "La incertidumbre solo se calcula para números reales: pide uno, como e1.h o abs(Z)":
        "The uncertainty is only calculated for real numbers: ask for one, like e1.h or abs(Z)",
    "sin incertidumbre: al variar {} no hay resultado":
        "no uncertainty: there is no result when {} varies",
    "al variar {} solo hay resultado hacia un lado: la incertidumbre es orientativa":
        "when {} varies there is only a result on one side: the uncertainty is approximate",
    "el resultado no varía en línea recta con {} en ese margen: la incertidumbre es orientativa":
        "the result does not vary in a straight line with {} over that range: the uncertainty is "
        "approximate",
    "\n\nLo que aporta cada dato a la incertidumbre:":
        "\n\nWhat each value contributes to the uncertainty:",
    "\nLo que aporta cada dato a la incertidumbre:":
        "\nWhat each value contributes to the uncertainty:",

    # --- recovery.py ---
    "no se puede bloquear un archivo en {}": "cannot lock a file in {}",
    "El archivo ya no existe: al guardar se vuelve a crear.":
        "The file no longer exists: saving creates it again.",
    "El archivo ha cambiado después de esta copia: si la recuperas y la guardas, "
    "se pierden esos cambios.":
        "The file has changed since this copy: if you recover it and save it, "
        "those changes are lost.",

    # --- tui/app.py ---
    "Salir sin guardar": "Quit without saving",
    "Buscar un comando…": "Search for a command…",
    "Buscar un tema…": "Search for a theme…",
    "Estados y saturación de un fluido, con su diagrama":
        "States and saturation of a fluid, with its diagram",
    "Aire húmedo: estados, procesos y diagrama psicrométrico":
        "Moist air: states, processes and psychrometric chart",
    "Ingeniería naval": "Naval engineering",
    "Casco en 3D, hidrostáticas y estabilidad": "3D hull, hydrostatics and stability",
    "Tabla periódica": "Periodic table",
    "Los 118 elementos y sus propiedades": "The 118 elements and their properties",
    "Catálogo con ficha, diagrama de Ashby y curva σ-ε":
        "Catalog with data sheet, Ashby diagram and σ-ε curve",
    "Elegir": "Pick",
    "Salir": "Quit",
    "Herramientas": "Tools",
    "Hoja": "Sheet",
    "Volver a la Hoja": "Go back to the Sheet",
    "Tema": "Theme",
    "Cambiar los colores de la interfaz": "Change the colors of the interface",
    "Abrir Sextant en español": "Open Sextant in Spanish",
    "Abrir Sextant en inglés": "Open Sextant in English",
    "Incertidumbre con {} cifras": "Uncertainty with {} digits",
    "Incertidumbre con 1 cifra": "Uncertainty with 1 digit",
    "P = 1058 ± 28 W, en vez de 1060 ± 30 W": "P = 1058 ± 28 W, instead of 1060 ± 30 W",
    "P = 1060 ± 30 W, en vez de 1058 ± 28 W": "P = 1060 ± 30 W, instead of 1058 ± 28 W",
    "Gráficas con coma decimal": "Plots with a decimal comma",
    "Gráficas con punto decimal": "Plots with a decimal point",
    "0,5 en vez de 0.5, en las gráficas que se exportan": "0,5 instead of 0.5, in exported plots",
    "0.5 en vez de 0,5, en las gráficas que se exportan": "0.5 instead of 0,5, in exported plots",
    "Las próximas gráficas que exportes llevarán coma decimal": "The next plots you export will have a decimal comma",
    "Las próximas gráficas que exportes llevarán punto decimal": "The next plots you export will have a decimal point",
    "Teclas": "Keys",
    "Ocultar el panel de teclas": "Hide the keys panel",
    "Ver las teclas que se pueden usar aquí": "Show the keys you can use here",
    "Restaurar": "Restore",
    "Volver al tamaño normal": "Go back to the normal size",
    "Maximizar": "Maximize",
    "Ampliar la zona activa a toda la pantalla": "Expand the active area to the whole screen",
    "Captura": "Screenshot",
    "Guardar la pantalla como imagen SVG": "Save the screen as an SVG image",
    "Cerrar Sextant": "Close Sextant",
    "Idioma guardado: cierra Sextant y vuelve a abrirlo":
        "Language saved: close Sextant and open it again",

    # --- tui/elements_view.py ---
    "Añadido a la Hoja como {}": "Added to the Sheet as {}",
    "Fuentes: IUPAC/CIAAW (masa), NIST (ionización) y PubChem (lo demás)":
        "Sources: IUPAC/CIAAW (mass), NIST (ionization) and PubChem (everything else)",
    "Escribe un símbolo para ir a él (Fe)": "Type a symbol to go to it (Fe)",
    "Mover": "Move",
    "Normal/ampliada": "Standard/long",
    "Orbitales": "Orbitals",
    "A la Hoja": "To the Sheet",
    "Bloques: ": "Blocks: ",
    "  Buscando: {}": "  Searching: {}",
    "Más datos": "More data",
    "Volver": "Back",

    # --- tui/fluid_catalog.py ---
    "Catálogo de sustancias": "Substance catalog",
    "Busca: agua, amoniaco, R744, metano…": "Search: water, ammonia, R744, methane…",
    "Escribe para filtrar · ↑↓ elegir · Enter elige · Esc cierra":
        "Type to filter · ↑↓ pick · Enter selects · Esc closes",
    "Cargando las sustancias de CoolProp…": "Loading the CoolProp substances…",
    "Ninguna sustancia coincide con «{}»": 'No substance matches "{}"',
    "Catálogo": "Catalog",
    "Cerrar": "Close",

    # --- tui/function_menu.py ---
    "Funciones": "Functions",
    "Escribe para buscar una función: integral, media, mezcla…":
        "Type to search for a function: integral, mean, mix…",
    "Ninguna función coincide": "No function matches",
    "↑↓ elegir · Enter o Tab avanza · escribe para buscar · Esc cierra":
        "↑↓ pick · Enter or Tab moves on · type to search · Esc closes",
    "↓ o Enter va a la lista · Esc borra la búsqueda":
        "↓ or Enter goes to the list · Esc clears the search",
    "Enter inserta la línea en la Hoja · Tab casilla siguiente · Esc cierra":
        "Enter inserts the line in the Sheet · Tab next box · Esc closes",
    "Enter inserta la línea · Esc vuelve a la lista":
        "Enter inserts the line · Esc goes back to the list",

    # --- tui/lines_plan.py ---
    "Longitudinal": "Sheer plan",
    "Horizontal": "Half-breadth plan",
    "Transversal": "Body plan",
    "popa": "aft",
    "proa": "bow",

    # --- tui/material_filters.py ---
    "Filtros": "Filters",
    "Qué tiene que cumplir": "What it has to meet",
    "Propiedades, entre un mínimo y un máximo": "Properties, between a minimum and a maximum",
    "Da igual": "Any",
    "Tracción que debe aguantar [MPa]": "Tension it must withstand [MPa]",
    "Coeficiente de seguridad": "Safety factor",
    "mín.": "min.",
    "máx.": "max.",
    "Ver {} de {} materiales": "See {} of {} materials",
    "Ningún material cumple todo": "No material meets everything",
    "A otros {} les falta algún dato de los que pides: no se pueden comprobar.":
        "Another {} lack some of the values you ask for: they cannot be checked.",
    "La tracción se compara con Sy o, en los compuestos y los plásticos que no lo tienen, con Su. "
    "Las cerámicas y las maderas no entran: solo hay datos a flexión.":
        "Tension is compared with Sy or, in composites and in plastics without it, with Su. "
        "Ceramics and woods are left out: there is only flexural data.",
    "Agua: solo las aleaciones que valoran las fuentes citadas en la ficha. Precio, "
    "soldabilidad o reciclaje no están: no hay una fuente abierta con esos datos.":
        "Water: only the alloys rated by the sources cited in the data sheet. Price, "
        "weldability and recycling are not here: no open source has that data.",
    "«{}» no es un número": '"{}" is not a number',
    "Tab casilla siguiente · Enter aplica · Ctrl+L borra todo · Esc vuelve":
        "Tab next box · Enter applies · Ctrl+L clears everything · Esc goes back",
    "Regular o mejor": "Fair or better",
    "Buena o mejor": "Good or better",
    "Excelente o inerte": "Excellent or inert",
    "Resistencia media o alta": "Medium or high resistance",
    "Resistencia alta": "High resistance",
    "Temperatura del ensayo (compuestos)": "Test temperature (composites)",
    "Borrar todo": "Clear everything",

    # --- tui/materials_view.py ---
    "Materiales · {} de {}": "Materials · {} of {}",
    "a otros {} les falta algún dato": "another {} lack some value",
    "Busca: 7075, titanio, rho<3000 and Sy>400…": "Search: 7075, titanium, rho<3000 and Sy>400…",
    "Ningún material coincide con «{}»": 'No material matches "{}"',
    "Variante {} de {}: {}": "Variant {} of {}: {}",
    "Añadido a la Hoja como {}, pero hay varias variantes con esos mismos datos: la Hoja usa la "
    "más desfavorable":
        "Added to the Sheet as {}, but several variants share that same data: the Sheet uses "
        "the least favorable one",
    "Variante": "Variant",
    "Diagrama": "Diagram",
    "Ampliar": "Enlarge",
    "Ampliar σ-ε": "Enlarge σ-ε",

    # --- tui/module_tab.py ---
    "Escribe los datos; Enter inserta la línea en la Hoja":
        "Write the values; Enter inserts the line in the Sheet",
    "Vista previa": "Preview",
    "{}, opcional": "{}, optional",
    "{1} por defecto · {0}": "{1} by default · {0}",
    "uno o varios, separados por comas": "one or more, separated by commas",
    "texto": "text",
    "entero": "integer",
    "número": "number",
    "número o complejo": "number or complex",
    "True o False": "True or False",
    "lista": "list",
    "lista de números": "list of numbers",
    "matriz": "matrix",
    "expresión": "expression",
    "resultado de otra línea": "result of another line",
    " o ": " or ",

    # --- tui/naval_view.py ---
    "hx cuadernas [m]": "hx stations [m]",
    "hz flotaciones [m]": "hz waterlines [m]",
    "Calado T [m]": "Draft T [m]",
    "Escora [°] (+ estribor)": "Heel [°] (+ starboard)",
    "Densidad [t/m³]": "Density [t/m³]",
    "Cartilla de semimangas [m]": "Table of offsets, half-breadths [m]",
    "Fila: cuaderna, de popa a proa · columna: flotación, de la quilla a la cubierta":
        "Row: station, from stern to bow · column: waterline, from keel to deck",
    "Regla": "Rule",
    "Casco en 3D": "3D hull",
    "Plano de formas": "Lines plan",
    "Caja de cuadernas": "Body plan",
    "Líneas de agua": "Half-breadth plan",
    "Longitudinales": "Sheer plan",
    "Estabilidad": "Stability",
    "Curva de áreas": "Sectional area curve",
    "El dibujo es de los últimos datos válidos": "The drawing uses the last valid data",
    "Estabilidad · cuaderna más ancha, vista desde popa (estribor a la derecha)":
        "Stability · widest station, seen from astern (starboard on the right)",
    "{} · n/N resalta una cuaderna": "{} · n/N highlights a station",
    "{} · pulsa f para verlo a pantalla completa": "{} · press f to see it full screen",
    "{} · cuaderna {}: x = {:g} m · semimanga {:.2f} m · área sumergida {:.2f} m²":
        "{} · station {}: x = {:g} m · half-breadth {:.2f} m · submerged area {:.2f} m²",
    "eslora a {:.2g} de la escala de la manga": "length at {:.2g} of the scale of the beam",
    "Curva de áreas · el área bajo la curva es ∇ = {}":
        "Sectional area curve · the area under the curve is ∇ = {}",
    "● ESTABLE": "● STABLE",
    "▲ INESTABLE": "▲ UNSTABLE",
    "■ INDIFERENTE": "■ NEUTRAL",
    "φ > {}°: GZ = GM·sen φ ya no es fiable": "φ > {}°: GZ = GM·sin φ is no longer reliable",
    "{} y {} → Hoja (Esc para volver a ella)": "{} and {} → Sheet (Esc to go back to it)",
    "Corrige los datos antes de enviarlos a la Hoja":
        "Fix the data before sending it to the Sheet",
    "La cartilla debe ser una matriz de números o el nombre de una de la Hoja":
        "The table of offsets must be a matrix of numbers or the name of one in the Sheet",
    "Girar": "Rotate",
    "Vista": "View",
    "Escora": "Heel",
    "Cuaderna": "Station",
    "Pantalla completa": "Full screen",
    "Corte": "Cut",
    "Líneas": "Lines",
    "Mar": "Sea",
    "Tablas": "Tables",
    "Vista inicial": "Initial view",
    "Casco/resultados": "Hull/results",
    "Escora φ": "Heel φ",
    "GZ = GM·sen φ": "GZ = GM·sin φ",
    "Momento Δ·GZ": "Moment Δ·GZ",
    "Volumen ∇": "Volume ∇",
    "Desplaz. Δ": "Displac. Δ",
    "LCB (popa)": "LCB (aft)",
    "XF (popa)": "XF (aft)",
    "Área flot.": "WP area",
    "x desde popa [m]": "x from aft [m]",

    # --- tui/orbital_view.py ---
    "Más puntos = más probable encontrar ahí el electrón. Los dos colores, con + y −, son el "
    "signo de ψ. Es un orbital hidrogenoide con la carga efectiva de Slater: la forma y los nodos son exactos "
    "para un solo electrón; el tamaño aquí es aproximado.":
        "More dots = more likely to find the electron there. The two colors, with + and −, are "
        "the sign of ψ. "
        "It is a hydrogen-like orbital with the effective charge from Slater's rules: the shape "
        "and the nodes are exact for a single electron; here the size is approximate.",
    "Subcapa": "Subshell",
    "Orbital": "Orbital",
    "Girar/parar": "Rotate/stop",
    "\nCarga efectiva: {:.2f}\n":
        "\nEffective charge: {:.2f}\n",
    "Nodos: {} radiales y {} angulares\n\n":
        "Nodes: {} radial and {} angular\n\n",

    # --- tui/plot_view.py ---
    "16×10 cm · ancho de página": "16×10 cm · page width",
    "8×6 cm · una columna": "8×6 cm · one column",
    "12×12 cm · cuadrada (1x1)": "12×12 cm · square (1x1)",
    "12×6 cm · apaisada (2:1)": "12×6 cm · landscape (2:1)",
    "Archivo · .pdf, .svg o .png": "File · .pdf, .svg or .png",
    "grafica.pdf, o con otra medida: grafica.pdf 10x7":
        "plot.pdf, or with another size: plot.pdf 10x7",
    "Guardada en {}": "Saved to {}",
    "Guardada en {}   ·   en LaTeX: \\includegraphics{{{}}}":
        "Saved to {}   ·   in LaTeX: \\includegraphics{{{}}}",
    "Enter en el archivo guarda · Tab tamaño y resolución · Esc cancela":
        "Enter in the file box saves · Tab size and resolution · Esc cancels",
    "Azimut": "Azimuth",
    "Elevación": "Elevation",
    "Vista clásica": "Default view",
    "Exportar": "Export",
    "grafica.pdf": "plot.pdf",

    # --- tui/psychro_view.py ---
    "Exportar diagrama": "Export diagram",
    "Diagrama/tabla": "Diagram/table",
    "Datos: T Twb Tdp HR W h v": "Values: T Twb Tdp RH W h v",
    "P o altitud · vacía: 1 atm": "P or altitude · empty: 1 atm",
    "altitud=1500": "altitude=1500",
    "Calcular": "Calculate",
    "Historial": "History",
    "unir estados": "join states",
    "Escribe dos datos y pulsa Enter": "Write two values and press Enter",
    "En la presión escribe P=... o altitud=...": "In the pressure box write P=... or altitude=...",
    "{} · aire húmedo a {}": "{} · moist air at {}",
    "Enter en la tabla: enviar el estado a la Hoja":
        "Enter on the table: send the state to the Sheet",
    "carta.pdf": "chart.pdf",
    "q sensible  {:.5g} kJ/kg": "sensible q  {:.5g} kJ/kg",
    "q latente   {:.5g} kJ/kg": "latent q    {:.5g} kJ/kg",
    "q total     {:.5g} kJ/kg": "total q     {:.5g} kJ/kg",
    "Proceso {} → {}": "Process {} → {}",
    " (por kg de aire seco)\n": " (per kg of dry air)\n",
    "{} → Hoja (usa {}.h, proceso({}, ...))": "{} → Sheet (use {}.h, process({}, ...))",
    "estado entero (a1.h, a1.W...)": "whole state (a1.h, a1.W...)",
    "h  entalpía": "h  enthalpy",
    "W  humedad absoluta": "W  humidity ratio",
    "HR  humedad relativa": "RH  relative humidity",
    "T  temperatura seca": "T  dry-bulb temperature",
    "Twb  temperatura húmeda": "Twb  wet-bulb temperature",
    "Tdp  temperatura de rocío": "Tdp  dew-point temperature",
    "v  volumen específico": "v  specific volume",
    "rho  densidad": "rho  density",
    "pv  presión de vapor": "pv  vapor pressure",
    "cp  calor específico": "cp  specific heat",
    "aire: estado del aire húmedo con CoolProp": "air: state of moist air with CoolProp",
    "Propiedad que se calcula": "Property to calculate",
    "Dos datos (HR en %)": "Two values (RH in %)",
    "Presión o altitud · vacía: 1 atm": "Pressure or altitude · empty: 1 atm",
    "Escribe el valor de los dos datos": "Write the value of the two properties",
    "Los dos datos deben ser propiedades distintas": "The two values must be different properties",

    # --- tui/sheet_tab.py ---
    "Ninguna función empieza por {}": "No function starts with {}",
    "No se pudo abrir: {}": "Could not open: {}",
    "No se pudo guardar: {}": "Could not save: {}",
    "Esta línea no es una gráfica": "This line is not a plot",
    "La tabla paramétrica se calcula con Ctrl+R; después, Ctrl+G la dibuja":
        "The parametric table is calculated with Ctrl+R; then Ctrl+G plots it",
    "Guardar como: escribe el archivo y pulsa Enter · Esc cancela":
        "Save as: write the file name and press Enter · Esc cancels",
    "Abrir: escribe el archivo y pulsa Enter · Esc cancela":
        "Open: write the file name and press Enter · Esc cancels",
    "⚠ sin copia de recuperación: {}": "⚠ no recovery copy: {}",
    "Hay cambios sin guardar": "There are unsaved changes",
    "Abrir sin guardar": "Open without saving",
    "Cancelar": "Cancel",
    "Ese archivo ya existe": "That file already exists",
    "Elegir otro nombre": "Choose another name",
    "Sobrescribir": "Overwrite",
    "Sextant se cerró sin guardar esta hoja": "Sextant closed without saving this sheet",
    "Copias que quedan por ver: {}": "Copies still to review: {}",
    "Recuperar": "Recover",
    "Descartar": "Discard",
    "Ahora no": "Not now",
    "recuperada: Ctrl+S la guarda": "recovered: Ctrl+S saves it",
    "Valor inicial de {}:": "Initial value of {}:",
    "Solo se usa al resolver: es el punto de partida del método numérico.":
        "It is only used when solving: it is the starting point of the numerical method.",
    "Ctrl+G dibuja {}": "Ctrl+G plots {}",
    "Ctrl+P herramientas: termodinámica, psicrometría, materiales y más\n"
    "P1 = 10 [bar]   asigna (unidades entre corchetes)\n"
    "W = m*(h1 - h2) [kJ]   la unidad del final se aplica a todo\n"
    "P_1 * V_1 [m^3] = W_12   despeja la única incógnita (el corchete pegado es su unidad)\n"
    "V = 230 ± 2 [V]   dato con incertidumbre (también con +/-)\n"
    "Ctrl+R o F2 resuelve la hoja como sistema: ecuaciones en cualquier orden (⧗ sistema)\n"
    "T2 ~ 300 [C]   valor inicial · 0 <= x2 <= 1  o  x2 >= 0   límites\n"
    "barrido(P1, 1 [bar], 9 [bar], eta)   tabla paramétrica (con Ctrl+R; Ctrl+G la dibuja)\n"
    "\"comentario\"  o  // comentario   ·   texto entre comillas simples: 'R134a'\n"
    "Ctrl+F menú de funciones · Tab completa el nombre de una función\n"
    "Ctrl+S guarda · Ctrl+O abre un .sx · Ctrl+G abre la gráfica de la línea\n"
    "Ctrl+L exporta la hoja a LaTeX":
        "Ctrl+P tools: thermodynamics, psychrometrics, materials and more\n"
        "P1 = 10 [bar]   assigns (units in brackets)\n"
        "W = m*(h1 - h2) [kJ]   the final unit applies to everything\n"
        "P_1 * V_1 [m^3] = W_12   solves for the only unknown (the bracket next to it is its "
        "unit)\n"
        "V = 230 ± 2 [V]   value with uncertainty (+/- also works)\n"
        "Ctrl+R or F2 solves the sheet as a system: equations in any order (⧗ system)\n"
        "T2 ~ 300 [C]   initial value · 0 <= x2 <= 1  or  x2 >= 0   limits\n"
        "sweep(P1, 1 [bar], 9 [bar], eta)   parametric table (with Ctrl+R; Ctrl+G plots it)\n"
        "\"comment\"  or  // comment   ·   text in single quotes: 'R134a'\n"
        "Ctrl+F function menu · Tab completes the name of a function\n"
        "Ctrl+S saves · Ctrl+O opens an .sx · Ctrl+G opens the plot of the line\n"
        "Ctrl+L exports the sheet to LaTeX",
    "▶ Resolver": "▶ Solve",
    "Guardar": "Save",
    "Abrir": "Open",
    "Gráfica": "Plot",
    "P1 = 10 [bar]   (Ctrl+S guarda, Ctrl+O abre)": "P1 = 10 [bar]   (Ctrl+S saves, Ctrl+O opens)",
    "resolviendo…": "solving…",
    "✓ resuelto: {}": "✓ solved: {}",
    "⧗ sistema · Ctrl+R": "⧗ system · Ctrl+R",
    "~ {}  valor inicial": "~ {}  initial value",
    "{}  límites": "{}  limits",
    "  ⚠ despejada": "  ⚠ solved",
    "⧗ Esta línea {}": "⧗ This line {}",
    "Límites de {}: {}": "Limits of {}: {}",
    "Gráfica {}D: {}\nCtrl+G la abre en el visor": "{}D plot: {}\nCtrl+G opens it in the viewer",
    "Solución del sistema (Ctrl+R)\n": "Solution of the system (Ctrl+R)\n",
    "\nBloques, en el orden en que se resuelven:\n":
        "\nBlocks, in the order they are solved:\n",
    "hoja sin guardar": "unsaved sheet",
    "hoja.sx": "sheet.sx",
    "Guardar como...": "Save as...",
    "Abrir el archivo...": "Open the file...",
    "guardada": "saved",
    "abierta": "opened",

    # --- tui/thermo_view.py ---
    "agua": "water",
    "Fluido": "Fluid",
    "Referencia (refrigerantes)": "Reference state (refrigerants)",
    "Propiedades": "Properties",
    "T=300 C (vacía: sat.)": "T=300 C (empty: sat.)",
    "Escribe dos propiedades y pulsa Enter": "Write two properties and press Enter",
    "{} → Hoja (usa {}.h, {}.s...)": "{} → Sheet (use {}.h, {}.s...)",
    "Error al dibujar: {}": "Drawing error: {}",
    "estado entero (e1.h, e1.s...)": "whole state (e1.h, e1.s...)",
    "s  entropía": "s  entropy",
    "T  temperatura": "T  temperature",
    "P  presión": "P  pressure",
    "u  energía interna": "u  internal energy",
    "x  título": "x  quality",
    "cv  calor específico a v cte.": "cv  specific heat at constant v",
    "mu  viscosidad": "mu  viscosity",
    "k  conductividad": "k  conductivity",
    "estado: propiedades de un fluido con CoolProp": "state: properties of a fluid with CoolProp",
    "Sustancia (agua, R134a…) · Ctrl+L: lista": "Substance (water, R134a…) · Ctrl+L: list",
    "Datos · con uno solo, saturación": "Values · with only one, saturation",
    "Escribe la sustancia": "Write the substance",
    "Escribe el valor del primer dato": "Write the value of the first property",
    "En saturación se inserta la tabla entera: elige «estado entero»":
        'In saturation the whole table is inserted: pick "whole state"',
    "gamma  cp/cv": "gamma  cp/cv",
    "R  constante del gas": "R  gas constant",
    "gas_ideal: propiedades de un gas ideal con cp variable":
        "ideal_gas: properties of an ideal gas with variable cp",
    "Datos · dos; de T, h y u, solo una": "Values · two; only one of T, h and u",
    "Un gas ideal necesita dos datos: escribe el valor del segundo":
        "An ideal gas needs two values: write the second one",

    # latex.py y sextant latex
    "Solo sale el resumen de este resultado; entero se ve en Sextant":
        "Only the summary of this result is shown; see it whole in Sextant",
    "La lista tiene {} elementos y aquí solo salen los primeros; entera se ve en Sextant":
        "The list has {} items and only the first ones are shown here; see it whole in Sextant",
    "La hoja está vacía: no hay nada que exportar": "The sheet is empty: there is nothing to export",
    "La hoja tiene errores y no se ha exportado:": "The sheet has errors and was not exported:",
    "Ya existe y no se ha sobrescrito: {}": "It already exists and was not overwritten: {}",
    "valor inicial": "initial value",
    "Aviso: {}": "Warning: {}",
    "Nota: {}": "Note: {}",
    "Solución del sistema": "Solution of the system",
    "línea {}: {}": "line {}: {}",
    "Generado por Sextant {} a partir de {}": "Generated by Sextant {} from {}",
    "una hoja sin guardar": "an unsaved sheet",
    "Para incluirlo en tu documento:": "To include it in your document:",
    "Tu preámbulo necesita (siunitx, de 2021 o posterior):":
        "Your preamble needs (siunitx, from 2021 or later):",
    "solo con pdflatex": "only with pdflatex",
    "El separador decimal es el de tu documento. Para fijar la coma o el punto:":
        "The decimal marker is the one of your document. To set a comma or a point:",
    "Si este archivo y sus gráficas están en una subcarpeta, por ejemplo «hojas», pon en el "
    "preámbulo dónde están las gráficas (la barra del final hace falta):":
        'If this file and its plots are in a subfolder, for example "sheets", say in the preamble '
        "where the plots are (the final slash is needed):",
    "hojas": "sheets",
    "Exportada a {}, con {}": "Exported to {}, with {}",
    "Exportada a {}": "Exported to {}",
    "(resuelta antes con Ctrl+R)": "(solved first with Ctrl+R)",
    "Ejemplos:\n\n"
    "  sextant latex ciclo.sx               ciclo.tex, para incluirlo con \\input en tu documento\n\n"
    "  sextant latex ciclo.sx --document    un documento completo, listo para compilar\n\n"
    "  sextant latex ciclo.sx -o cap2.tex   con otro nombre\n\n"
    "  sextant latex viga.sxe               el dibujo de una estructura, en TikZ; con --macros, más corto\n\n"
    "Las gráficas se guardan al lado, en PDF: ciclo-1.pdf, ciclo-2.pdf…\n"
    "Si la hoja necesita Ctrl+R, se resuelve antes. Lo que ya existe no se sobrescribe sin --force.":
        "Examples:\n\n"
        "  sextant latex cycle.sx               cycle.tex, to include it with \\input in your document\n\n"
        "  sextant latex cycle.sx --document    a complete document, ready to compile\n\n"
        "  sextant latex cycle.sx -o ch2.tex    with another name\n\n"
        "  sextant latex beam.sxe               the drawing of a structure, in TikZ; with --macros, shorter\n\n"
        "The plots are saved next to it, as PDF: cycle-1.pdf, cycle-2.pdf…\n"
        "If the sheet needs Ctrl+R, it is solved first. Existing files are not overwritten without "
        "--force.",
    "Exporta a LaTeX una hoja .sx, con sus gráficas en PDF, o el dibujo de una estructura .sxe.":
        "Exports to LaTeX an .sx sheet, with its plots as PDF, or the drawing of an .sxe structure.",
    "Archivo .tex (si no, el mismo nombre).": ".tex file (if not given, the same name).",
    "Un documento completo, en lugar de un fragmento.": "A complete document, instead of a fragment.",
    "Sobrescribe los archivos que ya existan.": "Overwrites the files that already exist.",
    "Con --force se sobrescriben.": "Use --force to overwrite.",
    # Ctrl+L en la Hoja
    "Exportar a LaTeX: escribe el archivo .tex y pulsa Enter · Esc cancela":
        "Export to LaTeX: write the .tex file and press Enter · Esc cancels",
    "No se pudo exportar: {}": "Could not export: {}",
    "hoja.tex": "sheet.tex",
    "Exportar a...": "Export to...",
    "Exportar la hoja a LaTeX": "Export the sheet to LaTeX",
    "Fragmento: para incluirlo con \\input en tu documento.\n"
    "Documento completo: listo para compilar.\n"
    "Las gráficas se guardan al lado, en PDF.":
        "Fragment: to include it with \\input in your document.\n"
        "Complete document: ready to compile.\n"
        "The plots are saved next to it, as PDF.",
    "Fragmento": "Fragment",
    "Documento completo": "Complete document",
    "exportando…": "exporting…",
    "no se ha exportado": "not exported",
    "Ya existen estos archivos": "These files already exist",
    "Exportar a LaTeX": "Export to LaTeX",
    "Guardar la hoja en un archivo .tex, con sus gráficas":
        "Save the sheet in a .tex file, with its plots",
    # circuits.py
    "cable": "wire",
    "resistencia": "resistor",
    "impedancia": "impedance",
    "condensador": "capacitor",
    "bobina": "inductor",
    "fuente de tensión continua": "DC voltage source",
    "fuente de tensión alterna": "AC voltage source",
    "fuente de corriente continua": "DC current source",
    "fuente de corriente alterna": "AC current source",
    "nudo": "node",
    "tierra": "ground",
    "terminal": "terminal",
    "transistor NPN": "NPN transistor",
    "diodo": "diode", "LED": "LED", "diodo zener": "Zener diode", "diodo Schottky": "Schottky diode",
    "fotodiodo": "photodiode", "tiristor": "thyristor", "triac": "triac", "transistor PNP": "PNP transistor",
    "MOSFET de canal N": "N-channel MOSFET", "MOSFET de canal P": "P-channel MOSFET",
    "JFET de canal N": "N-channel JFET", "JFET de canal P": "P-channel JFET", "IGBT": "IGBT",
    "amplificador operacional": "operational amplifier",
    "{} en {}": "{} at {}",
    "{} de {} a {}": "{} from {} to {}",
    "«{}»: no hay ningún elemento con terminales que se llame {}":
        "“{}”: there is no element with terminals called {}",
    "«{}»: {} no tiene terminales con nombre; usa su punto, {}":
        "“{}”: {} has no named terminals; use its point, {}",
    "«{}»: {} no tiene ese terminal. Tiene {}": "“{}”: {} does not have that terminal. It has {}",
    "No hay ningún elemento de tipo «{}»": "There is no element of type “{}”",
    "{}: un cable solo puede llevar el nombre de su corriente":
        "{}: a wire can only have the name of its current",
    "{}: el sentido de una fuente lo da su símbolo. Para invertirla, cambia sus extremos":
        "{}: the direction of a source is given by its symbol. To reverse it, swap its ends",
    "El nombre «{}» no vale: usa letras, números y _, como R_1":
        "The name “{}” is not valid: use letters, digits and _, like R_1",
    "Estilo desconocido: {}, {}": "Unknown style: {}, {}",
    "Hay dos elementos que se llaman {}": "There are two elements called {}",
    "{}: empieza y acaba en el mismo punto": "{}: starts and ends at the same point",
    "{}: es demasiado corto para dibujar su símbolo; sepáralo al menos {} cm":
        "{}: is too short to draw its symbol; make it at least {} cm long",
    "{}: acaba en {}, encima de {}, y ahí no conecta. Llévalo a uno de sus terminales: {}":
        "{}: ends at {}, on top of {}, and does not connect there. Take it to one of its terminals: {}",
    "{}: no entiendo el valor «{}». Escríbelo como {}":
        "{}: the value “{}” is not understood. Write it like {}",
    "{}: el valor «{}» tiene que llevar una unidad de [{}]": "{}: the value “{}” needs a unit of [{}]",
    "{}: el valor «{}» no lleva unidad": "{}: the value “{}” must not have a unit",
    "{}: la etiqueta «{}» no vale: both, name o value":
        "{}: the label “{}” is not valid: both, name or value",
    "Circuito generado por Sextant {}": "Circuit generated by Sextant {}",
    "Tu preámbulo necesita (circuitikz 1.4.6 o posterior, de 2022):":
        "Your preamble needs (circuitikz 1.4.6 or later, from 2022):",

    # circuit_view.py
    "{}: pasa por encima de {} y lo tapa": "{}: runs over {} and hides it",
    "Circuitos": "Circuits",
    "Dibujar un circuito y copiar su código circuitikz": "Draw a circuit and copy its circuitikz code",
    "Sextant se cerró sin guardar este circuito": "Sextant closed without saving this circuit",
    "circuito sin guardar": "unsaved circuit",
    "La copia {}": "The copy {}",
    "{} elementos": "{} elements",
    "circuito.sxc": "circuit.sxc",
    "Guardar como": "Save as",
    "Escribe el archivo y pulsa Enter · Esc cancela": "Type the file and press Enter · Esc cancels",
    "El archivo ha cambiado desde que lo abriste": "The file has changed since you opened it",
    "✓ Guardado en {}": "✓ Saved to {}",
    "No se ha abierto {}: {}": "{} was not opened: {}",
    "Abierto: {} elementos": "Opened: {} elements",
    "Recuperado: Ctrl+S lo guarda": "Recovered: Ctrl+S saves it",
    "{}: ahí se cruza con {}": "{}: it crosses {} there",
    "{}: ahí ya hay uno igual": "{}: there is already one just like it there",
    "No se ha girado. {}": "It was not rotated. {}",
    "No se ha reflejado. {}": "It was not mirrored. {}",
    "Reflejar": "Mirror",
    "Se reflejan los símbolos de más de dos terminales y los grupos. Lo demás: g lo gira y x lo invierte":
        "Symbols with more than two terminals and groups can be mirrored. For the rest, g rotates and x swaps the ends",

    # circuit_connections.py
    "Así, {} se soltaría de {}": "That would disconnect {} from {}",
    "Así se soltaría {}": "That would disconnect {}",
    "Así, {} se uniría con {}": "That would connect {} to {}",
    "Así, {} quedaría en corto": "That would short-circuit {}",

    # circuit_file.py
    "está dañado o no es un circuito de Sextant": "is damaged or is not a Sextant circuit",
    "{} (línea {})": "{} (line {})",
    "está dañado: el elemento {} no se entiende": "is damaged: element {} is not understood",
    "está dañado: el elemento {} tiene mal el campo «{}»": "is damaged: element {} has a wrong “{}” field",
    "el elemento {} es de un tipo que este Sextant no conoce: «{}»":
        "element {} is of a kind this Sextant does not know: “{}”",
    "es del formato {}, de un Sextant más nuevo; este ({}) solo abre hasta el {}. Actualiza Sextant":
        "has format {}, from a newer Sextant; this one ({}) only opens up to {}. Update Sextant",
    "Elige un elemento en la paleta de la derecha y haz clic en el dibujo para ponerlo: g lo gira. "
    "Para unir dos terminales, arrastra de uno a otro.":
        "Choose an element in the palette on the right and click on the drawing to place it: g rotates it. "
        "To join two terminals, drag from one to the other.",
    "Nombre": "Name",
    "Seleccionar · Enter: nada, aquí no hay ningún elemento · Tab: elegir uno · {}":
        "Select · Enter: nothing, there is no element here · Tab: pick one · {}",
    "Seleccionar · Enter: cambiar los datos de {} · Tab: el siguiente · {}":
        "Select · Enter: edit the data of {} · Tab: the next one · {}",
    "{} · Clic o Enter: ponerlo en {} · g: girar · Esc: soltarlo":
        "{} · Click or Enter: place it at {} · g: rotate · Esc: drop it",
    "{} · Clic o Enter: empezarlo en {} · Esc: soltarlo":
        "{} · Click or Enter: start it at {} · Esc: drop it",
    "{} · Clic o Enter: acabarlo en {} · Esc: cancelar":
        "{} · Click or Enter: finish it at {} · Esc: cancel",
    "Mover {} · Enter: dejarlo aquí, en {} · Esc: cancelar": "Move {} · Enter: leave it here, at {} · Esc: cancel",
    "Alargar {} · Enter: dejar el extremo en {} · e: el otro extremo · Esc: cancelar":
        "Stretch {} · Enter: leave the end at {} · e: the other end · Esc: cancel",
    "Duplicar {} · Enter: dejar la copia en {} · Esc: cancelar": "Duplicate {} · Enter: leave the copy at {} · Esc: cancel",
    "Grupo de {} · Enter: cambiar los datos de {} · Espacio: ponerlo o quitarlo · Esc: soltar el grupo · {}":
        "Group of {} · Enter: edit the data of {} · Space: add or remove it · Esc: drop the group · {}",
    "Grupo de {} · Enter: nada, aquí no hay ningún elemento · Esc: soltar el grupo · {}":
        "Group of {} · Enter: nothing, there is no element here · Esc: drop the group · {}",
    "Eso se hace de uno en uno: Esc suelta el grupo": "That is done one at a time: Esc drops the group",
    "Escribir · Enter: {} · Esc: cancelar": "Typing · Enter: {} · Esc: cancel",
    "guardar en ese archivo": "save to that file",
    "abrir ese archivo": "open that file",
    "guardar el código en ese archivo": "save the code to that file",
    "girar a ese ángulo": "turn to that angle",
    "Duplicar": "Duplicate",
    "Guardar .tex": "Save .tex",
    "Ver PDF": "View PDF",
    "Guardar el .tex": "Save the .tex",
    "Guardar el circuito en LaTeX": "Save the circuit as LaTeX",
    "Fragmento: para incluirlo con \\input en tu documento.\nDocumento completo: listo para compilar.":
        "Fragment: to include it with \\input in your document.\nComplete document: ready to compile.",
    "No hay vista previa: {}": "No preview: {}",
    "Compilando la vista previa…": "Compiling the preview…",
    "✓ Vista previa abierta: {}": "✓ Preview opened: {}",

    # preview.py
    "no hay LaTeX instalado (falta pdflatex). Con Ctrl+E puedes guardar el .tex":
        "LaTeX is not installed (pdflatex is missing). With Ctrl+E you can save the .tex",
    "LaTeX ha dado un error: {}": "LaTeX gave an error: {}",
    "no ha creado el PDF": "it did not create the PDF",
    "LaTeX ha tardado más de {} s y se ha parado": "LaTeX took more than {} s and was stopped",
    "no se ha podido abrir. Está en {}": "it could not be opened. It is at {}",

    # circuit_view.py
    "Ángulo": "Angle",
    "Escribe un número de grados, como 30 o 22.5": "Type a number of degrees, like 30 or 22.5",
    "Al grupo": "To group",
    "Todo": "All",
    "Cable": "Wire",
    "Resistencia": "Resistor",
    "Tensión": "Voltage",
    "Corriente": "Current",
    "Copiar código": "Copy code",
    "Alargar": "Stretch",
    "Invertir": "Reverse",
    "Borrar": "Delete",
    "Ambos": "Both",
    "El nombre": "The name",
    "El valor": "The value",
    "Se escribe": "Shown",
    "Texto al otro lado": "Text to the other side",
    "Ese texto no se puede pasar al otro lado": "That text cannot go to the other side",
    "Un cable no se gira: va de un punto a otro": "A wire is not rotated: it goes from one point to another",
    "Ese símbolo no tiene longitud": "That symbol has no length",
    "Ese símbolo no se puede invertir": "That symbol cannot be reversed",
    "Paleta": "Palette",
    "Copiar": "Copy",
    "tierra de señal": "signal ground",
    "masa del chasis": "chassis ground",
    "tierra de protección": "protective earth",
    "alimentación positiva": "positive supply",
    "alimentación negativa": "negative supply",
    "resistencia variable": "variable resistor",
    "potenciómetro": "potentiometer",
    "termistor": "thermistor",
    "fotorresistencia (LDR)": "photoresistor (LDR)",
    "varistor": "varistor",
    "condensador electrolítico": "electrolytic capacitor",
    "condensador variable": "variable capacitor",
    "bobina variable": "variable inductor",
    "bobinas acopladas": "coupled inductors",
    "transformador": "transformer",
    "batería": "battery",
    "generador": "generator",
    "fuente de tensión controlada por tensión": "voltage-controlled voltage source",
    "fuente de tensión controlada por corriente": "current-controlled voltage source",
    "fuente de corriente controlada por tensión": "voltage-controlled current source",
    "fuente de corriente controlada por corriente": "current-controlled current source",
    "interruptor": "switch",
    "pulsador": "push button",
    "contacto normalmente abierto": "normally open contact",
    "contacto normalmente cerrado": "normally closed contact",
    "conmutador": "changeover switch",
    "fusible": "fuse",
    "amperímetro": "ammeter",
    "voltímetro": "voltmeter",
    "óhmetro": "ohmmeter",
    "vatímetro": "wattmeter",
    "lámpara": "lamp",
    "motor": "motor",
    "Relación": "Ratio",
    "Ganancia": "Gain",
    "{}: no tiene ningún estado «{}»": "{}: it has no state “{}”",
    "{}: la posición del cursor va de 0 a 100 %": "{}: the wiper position goes from 0 to 100 %",
    "{}: solo unas bobinas acopladas llevan la inductancia de cada una":
        "{}: only coupled inductors have the inductance of each one",
    "{}: no lleva ningún valor": "{}: it has no value",
    "{}: no entiendo la relación «{}». Escríbela como 10:1": "{}: I cannot read the ratio “{}”. Write it like 10:1",
    "{}: M no puede ser mayor que √(L₁·L₂), que aquí es {} H":
        "{}: M cannot be greater than √(L₁·L₂), which here is {} H",
    "{}: hay {} elementos con {}, y no se sabe cuál la controla":
        "{}: there are {} elements with {}, so what controls it is not clear",
    "{}: solo una fuente dependiente lleva una tensión o corriente de control":
        "{}: only a dependent source has a controlling voltage or current",
    "{}: ningún elemento tiene una tensión que se llame {}": "{}: no element has a voltage called {}",
    "{}: ningún elemento tiene una corriente que se llame {}": "{}: no element has a current called {}",
    "{} vale {} en un sitio y {} en otro, y es el mismo nudo":
        "{} is {} in one place and {} in another, and it is the same node",
    "Interruptores": "Switches",
    "Medida": "Meters",
    "Lámparas y motores": "Lamps and motors",
    "Tierra de señal": "Signal ground",
    "Masa del chasis": "Chassis ground",
    "Tierra protección": "Protective earth",
    "Alimentación Vcc": "Supply Vcc",
    "Alimentación Vee": "Supply Vee",
    "Resist. variable": "Variable resistor",
    "Potenciómetro": "Potentiometer",
    "Termistor": "Thermistor",
    "Fotorresist. LDR": "Photoresistor LDR",
    "Varistor": "Varistor",
    "Cond. electrolítico": "Electrolytic cap.",
    "Cond. variable": "Variable capacitor",
    "Bobina variable": "Variable inductor",
    "Bobinas acopladas": "Coupled inductors",
    "Transformador": "Transformer",
    "Batería": "Battery",
    "Generador": "Generator",
    "Tensión dep. de U": "U controlled by U",
    "Tensión dep. de I": "U controlled by I",
    "Corriente dep. de U": "I controlled by U",
    "Corriente dep. de I": "I controlled by I",
    "Interruptor": "Switch",
    "Pulsador": "Push button",
    "Contacto NA": "NO contact",
    "Contacto NC": "NC contact",
    "Conmutador": "Changeover switch",
    "Fusible": "Fuse",
    "Amperímetro": "Ammeter",
    "Voltímetro": "Voltmeter",
    "Óhmetro": "Ohmmeter",
    "Vatímetro": "Wattmeter",
    "Lámpara": "Lamp",
    "Motor": "Motor",
    "/ para buscar": "/ to search",
    "Ningún elemento se llama así": "No element has that name",
    "Abierto": "Open",
    "Cerrado": "Closed",
    "En el 1": "At 1",
    "En el 2": "At 2",
    "Primario": "Primary",
    "Secundario": "Secondary",
    "Cursor %": "Wiper %",
    "Depende de": "Depends on",
    "Escribe la posición del cursor de 0 a 100, en %": "Write the wiper position from 0 to 100, in %",
    "Estado": "State",
    "Puntos": "Dots",
    "Resolución": "Analysis",
    "se resuelve": "can be solved",
    "solo se dibuja": "drawing only",
    "Prim.": "Prim.",
    "Secun.": "Sec.",
    "Buscar un elemento": "Find an element",
    "Abrir o cerrar un contacto": "Open or close a contact",
    "Al 2": "To 2",
    "Al 1": "To 1",
    "Buscar un elemento · Enter: cogerlo · ↑ ↓: elegir otro · Esc: dejar de buscar":
        "Find an element · Enter: take it · ↑ ↓: choose another · Esc: stop searching",
    "Cogerlo": "Take it",
    "Elegir otro": "Choose another",
    "Dejar de buscar": "Stop searching",
    "Buscar": "Find",
    "Menú": "Menu",
    "Eso no se abre ni se cierra": "That does not open or close",
    "Cambiar punto": "Move dot",
    "Valor": "Value",
    "Texto": "Text",
    "Ángulo °": "Angle °",
    "Al otro lado": "Other side",
    "Girar 90°": "Rotate 90°",
    "Girar −90°": "Rotate −90°",
    "Soltar": "Drop",
    "Dejarlo aquí": "Leave it here",
    "El otro extremo": "The other end",
    "La copia está encima del original: llévala a otro sitio": "The copy is on top of the original: take it elsewhere",
    "Ángulo, en grados": "Angle, in degrees",
    "0 es hacia la derecha, y crece en sentido antihorario · Enter: girar · Esc: cancelar":
        "0 points right, and it grows counterclockwise · Enter: rotate · Esc: cancel",
    "Eso no se gira": "That is not rotated",
    "Elementos": "Elements",
    "Conexiones": "Connections",
    "Pasivos": "Passive",
    "Fuentes": "Sources",
    "Semiconductores": "Semiconductors",
    "Nudo": "Node",
    "Tierra": "Ground",
    "Terminal": "Terminal",
    "Impedancia": "Impedance",
    "Condensador": "Capacitor",
    "Bobina": "Inductor",
    "Tensión continua": "DC voltage",
    "Tensión alterna": "AC voltage",
    "Corriente continua": "DC current",
    "Corriente alterna": "AC current",
    "Transistor NPN": "NPN transistor",
    "Diodo": "Diode", "Diodo zener": "Zener diode", "Diodo Schottky": "Schottky diode", "Fotodiodo": "Photodiode",
    "Tiristor": "Thyristor", "Triac": "Triac", "Transistor PNP": "PNP transistor", "MOSFET canal N": "N-ch. MOSFET",
    "MOSFET canal P": "P-ch. MOSFET", "JFET canal N": "N-ch. JFET", "JFET canal P": "P-ch. JFET",
    "Ampl. operacional": "Op amp",
    "Codo/recta": "Elbow/straight",
    "Encajar": "Fit",
    "Deshacer": "Undo",
    "Rehacer": "Redo",
    "No hay nada que deshacer": "There is nothing to undo",
    "No hay nada que rehacer": "There is nothing to redo",
    "Primero elige un elemento: Tab, un clic o el cursor encima":
        "First pick an element: Tab, a click or the cursor over it",
    "Los cables van rectos, en cualquier dirección": "Wires go straight, in any direction",
    "Los cables van en horizontal y vertical, con codo": "Wires go horizontally and vertically, with an elbow",
    "el circuito está vacío": "the circuit is empty",
    "No se ha copiado: {}": "Not copied: {}",
    "✓ Código copiado al portapapeles: {} líneas": "✓ Code copied to the clipboard: {} lines",
    "✓ Código enviado al portapapeles de la terminal: {} líneas":
        "✓ Code sent to the terminal clipboard: {} lines",
    "recto": "straight",
    "con codo": "with elbow",
    # Resolver circuitos
    "Corriente alterna · valores eficaces · f = {} · ω = {}": "AC · RMS values · f = {} · ω = {}",
    "Corriente alterna · valores eficaces": "AC · RMS values",
    "+ en el nudo {}, − en el {} · I positiva si {}": "+ at node {}, − at {} · I positive if it {}",
    "en el aire": "not connected",
    "TENSIONES DE LOS NUDOS": "NODE VOLTAGES",
    "ELEMENTOS": "ELEMENTS",
    "BALANCE DE POTENCIAS": "POWER BALANCE",
    "ni absorbe ni cede": "neither absorbs nor delivers",
    "absorbe": "absorbs",
    "cede": "delivers",
    "sale por el +": "leaves through the +",
    "entra por el +": "enters through the +",
    "la tierra": "ground",
    "✓ La potencia cedida es igual a la absorbida, y la solución cumple la ecuación propia de cada elemento.":
        "✓ The power delivered equals the power absorbed, and the solution meets each element's own equation.",
    "AVISOS": "WARNINGS",
    "absorbida": "absorbed",
    "cedida": "delivered",
    "suma": "sum",
    "Admitancias:": "Admittances:",
    "Corrientes que son incógnitas, y su sentido:": "Currents that are unknowns, and their direction:",
    "Corrientes que dan las fuentes de corriente:": "Currents set by the current sources:",
    "Las corrientes que salen de cada nudo suman 0. V(n) es la tensión del nudo n; la tierra es el nudo 0, con V(0) = 0.":
        "The currents leaving each node add up to 0. V(n) is the voltage of node n; ground is node 0, with V(0) = 0.",
    "Nudo {} ({}):": "Node {} ({}):",
    "Ninguna: no hay corrientes desconocidas.": "None: there are no unknown currents.",
    "Una fila por ecuación, en el mismo orden, en unidades del SI.":
        "One row per equation, in the same order, in SI units.",
    "Una por cada corriente desconocida. Un contacto cerrado, un fusible, un amperímetro o una bobina en continua son fuentes de 0 V. Las bobinas acopladas y el transformador añaden dos.":
        "One for each unknown current. A closed contact, a fuse, an ammeter or an inductor in DC are 0 V sources. Coupled inductors and the transformer add two.",
    "la corriente de {}, del nudo {} al {} por dentro del elemento":
        "the current of {}, from node {} to {} through the element",
    "{} e {}": "{} and {}",
    "{} y {}": "{} and {}",
    "El nudo {} ({}) no tiene ningún camino hasta la tierra, y su tensión no se puede saber":
        "Node {} ({}) has no path to ground, and its voltage cannot be known",
    "Los nudos {} ({}) no tienen ningún camino hasta la tierra, y sus tensiones no se pueden saber":
        "Nodes {} ({}) have no path to ground, and their voltages cannot be known",
    "No hay una solución única: {} puede valer cualquier cosa":
        "There is no unique solution: {} can take any value",
    "No hay una solución única: {} pueden valer cualquier cosa":
        "There is no unique solution: {} can take any value",
    "«{}»: escribe un número, como {}": "“{}”: type a number, such as {}",
    "«{}»: esa unidad no es de frecuencia": "“{}”: that is not a unit of frequency",
    "La frecuencia tiene que ser mayor que 0": "The frequency has to be greater than 0",
    "La frecuencia «{}» no se entiende: escríbela como 50 [Hz] o 314 [rad/s]":
        "The frequency “{}” is not understood: write it as 50 [Hz] or 314 [rad/s]",
    "No hay ninguna fuente independiente: no hay nada que resolver":
        "There is no independent source: there is nothing to solve",
    "Hay fuentes de continua ({}) y de alterna ({}). Se resuelve un solo régimen cada vez: quita unas u otras":
        "There are DC sources ({}) and AC sources ({}). Only one of the two can be solved at a time: remove the others",
    "Falta la tierra: pon una en el nudo que valga 0 V": "There is no ground: put one at the node that is at 0 V",
    "Falta un valor: {}": "A value is missing: {}",
    "Falta de qué depende: {}": "What controls it is missing: {}",
    "{}, primario": "{}, primary",
    "{}, secundario": "{}, secondary",
    "El generador se ha tomado como de continua. Si es de alterna, escribe la frecuencia":
        "The generator has been taken as DC. If it is AC, type the frequency",
    "En continua, un condensador es un circuito abierto: {}": "In DC, a capacitor is an open circuit: {}",
    "Cada lado de un transformador o de unas bobinas acopladas necesita su tierra":
        "Each side of a transformer or of coupled inductors needs its own ground",
    "Una fuente de corriente no fija la tensión: {}": "A current source does not set the voltage: {}",
    "{} forman un lazo sin ninguna impedancia, y su corriente no se puede saber":
        "{} form a loop with no impedance, and its current cannot be known",
    "corrientes del nudo {}": "currents at node {}",
    "El balance de potencias no cuadra: no se enseña ningún resultado. Es un fallo de Sextant":
        "The power balance does not add up: no results are shown. This is a bug in Sextant",
    "«{}» es una pulsación: va en la casilla de ω": "“{}” is an angular frequency: it goes in the ω box",
    "«{}» es una frecuencia: va en la casilla de f": "“{}” is a frequency: it goes in the f box",
    "No se resuelve: {}. Sextant solo lo dibuja": "Cannot be solved: {}. Sextant only draws it",
    "No se resuelve: {}. Sextant solo los dibuja": "Cannot be solved: {}. Sextant only draws them",
    "{}: su cable tiene uniones a la mitad y no se sabe de qué tramo es. Ponla en un cable sin uniones":
        "{}: its wire has junctions along it, so its section is not known. Put it on a wire without junctions",
    "{}: su valor tiene que ser mayor que 0": "{}: its value has to be greater than 0",
    "{}: en continua, un valor no lleva ángulo ni parte imaginaria":
        "{}: in DC, a value has no angle or imaginary part",
    "{}: una alimentación positiva no puede valer {}": "{}: a positive supply cannot be {}",
    "{}: una alimentación negativa lleva un valor negativo, como −{}":
        "{}: a negative supply takes a negative value, such as −{}",
    "Falta la frecuencia: hace falta para {}": "The frequency is missing: it is needed for {}",
    "{} tiene los dos extremos en el mismo nudo, y su corriente no se puede saber":
        "{} has both ends at the same node, and its current cannot be known",
    "Lo causan {}": "Caused by {}",
    "Lo causa {}": "Caused by {}",
    "La solución no cumple la ecuación de {}: no se enseña. Es un fallo de Sextant":
        "The solution does not meet the equation of {}: it is not shown. This is a bug in Sextant",
    "{}: hay otro cable en paralelo con el suyo, y no se sabe cómo se reparten la corriente":
        "{}: another wire is in parallel with its own, and how they share the current is not known",
    "{}: un transformador no funciona en continua": "{}: a transformer does not work in DC",
    "{} depende de {}, que no se puede calcular. {}": "{} depends on {}, which cannot be calculated. {}",
    "{} está en cortocircuito": "{} is short-circuited",
    "{} son incompatibles: forman un lazo y sus tensiones no suman 0":
        "{} are incompatible: they form a loop and their voltages do not add up to 0",
    "{}: vale 0. Si es un cortocircuito, pon un cable": "{}: it is 0. If it is a short circuit, use a wire",
    "{}, corriente": "{}, current",
    "{}, tensión": "{}, voltage",
    "Nudos": "Nodes",
    "Resultados o pasos": "Results or steps",
    "Frecuencia": "Frequency",
    "Pasos": "Steps",
    "Resultados": "Results",
    "Desplazar": "Scroll",
    "Resolver": "Solve",
    "La otra casilla": "The other box",
    "No se ha resuelto: {}": "Not solved: {}",
    # Binomial, Poisson, exponencial y ANOVA
    "{} tiene que ser un número sin unidades": "{} must be a number without units",
    "{} tiene que ser un número entero, 0 o mayor (no {:g})":
        "{} must be a whole number, 0 or more (not {:g})",
    "Binomial: P(X = k), P(X ≤ k) y colas, con n pruebas de probabilidad p":
        "Binomial: P(X = k), P(X ≤ k) and tails, with n trials of probability p",
    "k tiene que estar entre 0 y n, y n ser al menos 1 (k = {}, n = {})":
        "k must be between 0 and n, and n at least 1 (k = {}, n = {})",
    "Poisson: P(X = k), P(X ≤ k) y colas, con media λ": "Poisson: P(X = k), P(X ≤ k) and tails, with mean λ",
    "λ tiene que ser mayor que 0": "λ must be greater than 0",
    "Exponencial: P(X ≤ x), P(X > x) y densidad, con tasa λ (media 1/λ)":
        "Exponential: P(X ≤ x), P(X > x) and density, with rate λ (mean 1/λ)",
    "x no puede ser negativa en una exponencial": "x cannot be negative in an exponential",
    "ANOVA de un factor: ¿tienen la misma media todos los grupos?":
        "One-way ANOVA: do all the groups have the same mean?",
    "Hacen falta al menos 2 grupos: anova([1, 2, 3], [2, 3, 4])":
        "At least 2 groups are needed: anova([1, 2, 3], [2, 3, 4])",
    "Cada grupo necesita al menos 2 datos": "Each group needs at least 2 values",
    "Dentro de cada grupo todos los datos son iguales: no hay variación con la que comparar":
        "Within each group all the values are equal: there is no variation to compare with",
    "Exponencial(λ = {})": "Exponential(λ = {})",
    "Solo los últimos {} sumandos de {}": "Only the last {} terms of {}",
    "todas las medias son iguales": "all the means are equal",
    "al menos una media es distinta": "at least one mean is different",
    "grupo": "group",
    "variación": "variation",
    "suma de cuadrados": "sum of squares",
    "g.l.": "d.f.",
    "cuadrado medio": "mean square",
    "entre grupos": "between groups",
    "dentro de los grupos": "within groups",
    "total": "total",
    "ANOVA de un factor": "One-way ANOVA",
    "cuántas veces": "how many times",
    "número de pruebas": "number of trials",
    "tasa: 1/media": "rate: 1/mean",
    # Trifásica
    "Trifásica": "Three-phase",
    "estrella": "star",
    "linea": "line",
    "Carga trifásica en estrella o en triángulo, equilibrada o no: tensiones, corrientes y potencias":
        "Three-phase load in star or delta, balanced or not: voltages, currents and powers",
    "Condensadores en triángulo y en estrella para llegar a un cos φ, y el circuito resuelto con ellos":
        "Capacitors in delta and in star to reach a power factor, and the circuit solved with them",
    "una para las tres fases, o [Z_R, Z_S, Z_T]": "one for the three phases, or [Z_R, Z_S, Z_T]",
    "'estrella' o 'triangulo'": "'star' or 'delta'",
    "0 [ohm] si es ideal": "0 [ohm] if ideal",
    "'directa' o 'inversa'": "'direct' or 'inverse'",
    "'linea' o 'fase'": "'line' or 'phase'",
    "'ST' o 'RS'": "'ST' or 'RS'",
    "'i' (inductivo) o 'c' (capacitivo)": "'i' (lagging) or 'c' (leading)",
    "c, el resultado de trifasica, o 20 [kW]": "c, the result of three_phase, or 20 [kW]",
    "solo con 20 [kW]: 400 [V]": "only with 20 [kW]: 400 [V]",
    "solo con 20 [kW]: 0.7": "only with 20 [kW]: 0.7",
    "compensar pide el resultado de trifasica(...) o la potencia activa, como 20 [kW]":
        "compensate takes the result of three_phase(...) or the active power, such as 20 [kW]",
    "{} no puede ser «{}»: escribe {}": "{} cannot be “{}”: type {}",
    "{} tiene que ser un número, no una expresión con {}": "{} must be a number, not an expression with {}",
    "{} no puede ser infinito": "{} cannot be infinite",
    "{} tiene que ser un número mayor que 0": "{} must be a number greater than 0",
    "trifasica(400 [V], [10, 8+6j, 5-5j] [ohm])": "three_phase(400 [V], [10, 8+6j, 5-5j] [ohm])",
    "compensar(20 [kW], 0.95, 50 [Hz], tension=400 [V], desde=0.7)":
        "compensate(20 [kW], 0.95, 50 [Hz], voltage=400 [V], from_pf=0.7)",
    "{} tiene que ir de 0 a 1. Se escribe así: {}": "{} must be between 0 and 1. Write it like this: {}",
    "{} no puede ser «{}»: es un número sin unidad. Se escribe así: {}":
        "{} cannot be “{}”: it is a number with no unit. Write it like this: {}",
    "{} no puede ser «{}»: lleva una unidad como [{}]. Se escribe así: {}":
        "{} cannot be “{}”: it takes a unit such as [{}]. Write it like this: {}",
    "Da una impedancia, igual en las tres fases, o tres: [Z_{}, Z_{}, Z_{}]":
        "Give one impedance, the same in the three phases, or three: [Z_{}, Z_{}, Z_{}]",
    "Z_{} vale 0: sería un cortocircuito": "Z_{} is 0: it would be a short circuit",
    "La carga": "The load",
    "La secuencia": "The sequence",
    "La tensión": "The voltage",
    "La frecuencia": "The frequency",
    "La potencia": "The power",
    "El carácter": "The nature",
    "El origen de ángulos": "The angle origin",
    "La impedancia del neutro": "The neutral impedance",
    "La impedancia de la línea": "The line impedance",
    "El cos φ": "The power factor",
    "El cos φ que hay ahora": "The present power factor",
    "Una carga en triángulo no tiene neutro: quita ese dato": "A delta load has no neutral: remove that value",
    "Con la potencia hacen falta la tensión de línea y el cos φ que hay ahora. Se escribe así: {}":
        "With the power, the line voltage and the present power factor are needed. Write it like this: {}",
    "La carga ya lleva su tensión y su cos φ: quita tension y desde":
        "The load already has its voltage and its power factor: remove voltage and from_pf",
    "Esa carga ya lleva condensadores: usa la de antes de ponerlos":
        "That load already has capacitors: use the one from before they were connected",
    "La carga no consume potencia activa: no tiene un cos φ que corregir":
        "The load takes no active power: it has no power factor to correct",
    "La carga ya es capacitiva, con cos φ = {}: los condensadores no lo mejoran":
        "The load is already leading, with cos φ = {}: capacitors do not improve it",
    "La carga ya tiene cos φ = {}: no hacen falta condensadores":
        "The load already has cos φ = {}: no capacitors are needed",
    "Las dos baterías no dan lo mismo: no se enseña ningún resultado. Es un fallo de Sextant":
        "The two banks do not agree, so no result is shown. This is a bug in Sextant",
    "La instalación pasa a ser capacitiva: cede reactiva a la red":
        "The installation becomes leading: it gives reactive power to the network",
    "La carga es desequilibrada: la batería corrige el cos φ del conjunto, no el de cada fase":
        "The load is unbalanced: the bank corrects the overall power factor, not that of each phase",
    "Fases que la red ve ya capacitivas: {}": "Phases that the network now sees as leading: {}",
    "El cos φ queda en {} y no en {}: con los condensadores cambia la tensión de la carga":
        "The power factor ends up at {} and not {}: the capacitors change the load voltage",
    "Triángulo": "Delta",
    "Estrella sin neutro": "Star with no neutral",
    "Estrella con neutro ideal": "Star with an ideal neutral",
    "Estrella con neutro de {}": "Star with a neutral of {}",
    "equilibrada": "balanced",
    "desequilibrada": "unbalanced",
    "secuencia directa (RST)": "direct sequence (RST)",
    "secuencia inversa (TSR)": "inverse sequence (TSR)",
    "U_{} a 0°": "U_{} at 0°",
    "línea de {} por fase": "line of {} per phase",
    "la potencia que da la red es igual a la absorbida": "the power given by the network equals the power absorbed",
    "RED": "NETWORK",
    "CARGA": "LOAD",
    "PASOS": "STEPS",
    "CORRIENTES DE LÍNEA": "LINE CURRENTS",
    "NEUTROS (N, el de la red; N', el de la carga)": "NEUTRALS (N, the network's; N', the load's)",
    "Los dos están a la misma tensión: U_NN' = 0": "Both are at the same voltage: U_NN' = 0",
    "U_NN' = {}, y U_N'N, la del neutro de la carga respecto al de la red, {}":
        "U_NN' = {}, and U_N'N, the load neutral with respect to the network's, {}",
    "Total": "Total",
    "Línea": "Line",
    "Neutro": "Neutral",
    "Red": "Network",
    "Condensadores": "Capacitors",
    "El neutro es ideal: N' está a la tensión de N, y cada fase va por su cuenta":
        "The neutral is ideal: N' is at the voltage of N, and each phase works on its own",
    "Nudo N': las corrientes de las tres fases suman 0": "Node N': the three phase currents add up to 0",
    "Nudo N': lo que llega por las fases es lo que se va por el neutro":
        "Node N': what arrives through the phases leaves through the neutral",
    "Nudos R', S' y T': lo que llega por la línea se va por el triángulo":
        "Nodes R', S' and T': what arrives through the line leaves through the delta",
    "La solución de las tres ecuaciones": "The solution of the three equations",
    "Corriente de cada fase": "Current of each phase",
    "Corriente de cada impedancia": "Current of each impedance",
    "Tensión de cada impedancia": "Voltage of each impedance",
    "Corrientes de línea, por la 1.ª ley de Kirchhoff": "Line currents, by Kirchhoff's current law",
    "Potencia compleja, S = U·I*": "Complex power, S = U·I*",
    "en triángulo": "in delta",
    "en estrella": "in star",
    "cada uno, a {}": "each, at {}",
    "antes": "before",
    "después": "after",
    "cos φ de la red": "network cos φ",
    "Tres condensadores iguales, a {}, junto a la carga": "Three equal capacitors, at {}, next to the load",
    "Resuelto otra vez con los condensadores puestos, en triángulo y en estrella: cos φ = {}":
        "Solved again with the capacitors connected, in delta and in star: cos φ = {}",
    "La potencia de ahora y la que se quiere: misma P, con cos φ = {}":
        "The present power and the wanted one: same P, with cos φ = {}",
    "Lo que ponen los condensadores": "What the capacitors provide",
    "Admitancia de cada uno en triángulo: S = U·I* = Y*·|U|² en cada lado":
        "Admittance of each one in delta: S = U·I* = Y*·|U|² on each side",
    "Capacidad, con Y = jωC y ω = 2πf = {}; en estrella, el triple":
        "Capacitance, with Y = jωC and ω = 2πf = {}; in star, three times as much",
    # Laplace
    "Laplace": "Laplace",
    "La transformada de Laplace va sin unidades: quita el corchete":
        "The Laplace transform takes no units: remove the bracket",
    "Escribe una función de {}, como {}": "Type a function of {}, such as {}",
    "Tiene que ser una función de {}, y aparece {}. Con parámetros, escríbela entre comillas":
        "It must be a function of {}, but {} appears. With parameters, type it in quotes",
    "{} no tiene transformada de Laplace, o SymPy no la sabe hallar":
        "{} has no Laplace transform, or SymPy cannot find it",
    "Transformada de Laplace de f(t), con sus pasos; el resultado es .F":
        "Laplace transform of f(t), with its steps; the result is .F",
    "Transformada inversa de F(s) por fracciones simples; el resultado es .f":
        "Inverse transform of F(s) by partial fractions; the result is .f",
    "F(s) lleva e^(a·s) con a positiva: sería una función que empieza antes de t = 0":
        "F(s) has e^(a·s) with a positive: it would be a function that starts before t = 0",
    "F(s) tiene que ser un cociente de polinomios en s, quizá con retardos e^(−a·s)":
        "F(s) must be a quotient of polynomials in s, possibly with delays e^(−a·s)",
    "El numerador es de mayor grado que el denominador: no es la transformada de una función":
        "The numerator has a higher degree than the denominator: it is not the transform of a function",
    "No se pueden hallar las raíces de {}": "The roots of {} cannot be found",
    "No se sabe si las raíces de {} son reales o complejas: da un valor a los parámetros":
        "The roots of {} may be real or complex: give the parameters a value",
    "La función hallada no vuelve a dar F(s): no se enseña. Es un fallo de Sextant":
        "The function found does not give F(s) back, so it is not shown. This is a bug in Sextant",
    "raíces complejas repetidas": "repeated complex roots",
    "Converge para cualquier s": "Converges for any s",
    "Converge si Re(s) > {}": "Converges if Re(s) > {}",
    "propiedad": "property",
    "Transformada de Laplace de {}": "Laplace transform of {}",
    "retardo": "delay",
    "fracción simple": "partial fraction",
    "Transformada inversa de {}, para t ≥ 0": "Inverse transform of {}, for t ≥ 0",
    "Con retardo, e^(−a·s)·G(s) → g(t − a)·u(t − a)": "With a delay, e^(−a·s)·G(s) → g(t − a)·u(t − a)",
    "Comprobado: su transformada vuelve a dar F(s)": "Checked: its transform gives F(s) back",
    "No se ha enviado a la Hoja: {}": "Not sent to the Sheet: {}",
    "No se puede enseñar: {}": "It cannot be shown: {}",
    "No se puede dibujar: {}": "It cannot be drawn: {}",
    "es un fallo de Sextant, no tuyo ({}). {}": "it is a bug in Sextant, not your mistake ({}). {}",
    "El circuito sigue abierto": "The circuit is still open",
    "El dibujo sigue abierto": "The drawing is still open",
    "Seleccionar · Enter: cambiar los datos del dibujo · Tab: elegir un elemento · {}":
        "Select · Enter: edit the drawing's settings · Tab: pick an element · {}",
    # Thévenin, la incógnita, la Hoja y LaTeX
    "Corrientes de cada nudo": "Currents at each node",
    "Ecuaciones que añaden las fuentes de tensión": "Equations added by the voltage sources",
    "Sistema": "System",
    "Solución": "Solution",
    "Una potencia positiva es absorbida y una negativa, cedida.":
        "A positive power is absorbed and a negative one is supplied.",
    "Resultados de la solución {}": "Results of solution {}",
    "Circuito resuelto por Sextant {}": "Circuit solved by Sextant {}",
    "binómica": "rectangular",
    "polar": "polar",
    "tensión": "voltage",
    "Tensiones de los nudos": "Node voltages",
    "elemento": "element",
    "Tensión, corriente y potencia de cada elemento": "Voltage, current and power of each element",
    "Balance de potencias": "Power balance",
    "Circuito: datos y ecuaciones de los nudos. Se resuelve con Ctrl+R":
        "Circuit: data and node equations. Ctrl+R solves it",
    "el dato; la parte con j obliga a que {} sea real": "the given value; the j part forces {} to be real",
    "La otra solución es {} = {}": "The other solution is {} = {}",
    "el dato": "the given value",
    "hallado por el editor de circuitos": "found by the circuit editor",
    "El equivalente no da lo mismo que el circuito: no se enseña. Es un fallo de Sextant":
        "The equivalent does not match the circuit, so it is not shown. This is a bug in Sextant",
    "Escribe la carga, como R_1, o dos nudos, como 1, 0": "Type the load, such as R_1, or two nodes, such as 1, 0",
    "Los dos nudos son el mismo: elige dos distintos": "Both nodes are the same one: choose two different nodes",
    "No hay ningún elemento que se llame {}": "There is no element called {}",
    "{} no puede ser la carga: tiene que ser un elemento de dos terminales":
        "{} cannot be the load: it must be a two-terminal element",
    "Equivalente entre A y B": "Equivalent between A and B",
    "A está en el nudo {} y B, en el {}.": "A is at node {} and B, at node {}.",
    "Las fuentes independientes, a 0: las de tensión son un cable y las de corriente, un circuito abierto. Las dependientes se quedan.":
        "The independent sources are set to 0: voltage sources become a wire and current sources, an open circuit. Dependent sources stay.",
    "4. Los equivalentes": "4. The equivalents",
    "no existe": "does not exist",
    "infinita": "infinite",
    "5. Comprobación con la carga": "5. Check with the load",
    "La tensión de A a B y la corriente que entra en la carga por A son las mismas:":
        "The voltage from A to B and the current entering the load at A are the same:",
    "No hay ningún nudo {}. Hay del 0 al {}": "There is no node {}. They go from 0 to {}",
    "{} depende de {}, que es de {}: si se quita, el circuito cambia. No se puede hallar su equivalente":
        "{} depends on {}, which belongs to {}: removing it changes the circuit. Its equivalent cannot be found",
    "La carga es {}, y se quita. A es el terminal del + y B, el del −.":
        "The load is {}, and it is removed. A is the + terminal and B, the − one.",
    "No se quita nada. A es el primer nudo elegido, el +, y B, el segundo.":
        "Nothing is removed. A is the first node chosen, the + one, and B, the second.",
    "1. Circuito sin la carga": "1. Circuit without the load",
    "1. El circuito, con A y B": "1. The circuit, with A and B",
    "2. Tensión en vacío": "2. Open-circuit voltage",
    "{} es la tensión de A a B sin nada conectado.": "{} is the voltage from A to B with nothing connected.",
    "2. Corriente de cortocircuito": "2. Short-circuit current",
    "En vacío, el circuito no tiene solución. {} es la corriente de A a B con los dos unidos por un cable, que en las ecuaciones es A–B.":
        "With nothing connected, the circuit has no solution. {} is the current from A to B when a wire joins them, called A–B in the equations.",
    "3. Impedancia equivalente": "3. Equivalent impedance",
    "3. Resistencia equivalente": "3. Equivalent resistance",
    "Una fuente de prueba, que en las ecuaciones es A–B, mete 1 A por A y lo saca por B.":
        "A test source, called A–B in the equations, pushes 1 A into A and takes it out at B.",
    "Una fuente de prueba de 1 V entre A y B, que en las ecuaciones es A–B, no da corriente: la impedancia es infinita.":
        "A 1 V test source between A and B, called A–B in the equations, supplies no current: the impedance is infinite.",
    "No hay equivalente de Thévenin: la impedancia es infinita. El circuito se comporta como una fuente de corriente ideal.":
        "There is no Thévenin equivalent: the impedance is infinite. The circuit behaves as an ideal current source.",
    "Sin la carga no hay ningún equivalente. {}": "Without the load there is no equivalent. {}",
    "No hay equivalente de Norton: la impedancia es 0. El circuito se comporta como una fuente de tensión ideal.":
        "There is no Norton equivalent: the impedance is 0. The circuit behaves as an ideal voltage source.",
    "en el circuito entero": "in the whole circuit",
    "con el equivalente": "with the equivalent",
    "Ningún valor de {} hace que {} sea {}": "No value of {} makes {} equal to {}",
    "Ningún valor de {} hace que {} sea {}: la ecuación da {}, y tiene que ser mayor que 0":
        "No value of {} makes {} equal to {}: the equation gives {}, and it must be greater than 0",
    "entre {} y {}": "between {} and {}",
    "mayor que {}": "greater than {}",
    "menor que {}": "less than {}",
    "El dato {} = {} no basta para hallar {}: con su redondeo, sirve cualquier valor{}":
        "The given {} = {} is not enough to find {}: allowing for its rounding, any value{} fits",
    "Ojo: si el dato está redondeado, no basta: también sirve cualquier valor{}. Escríbelo con más cifras si las tienes.":
        "Note: if the given value is rounded, it is not enough: any value{} also fits. Write it with more digits if you "
        "have them.",
    "Ningún valor de {} hace que {} sea {}. Lo más parecido que puede ser es {}":
        "No value of {} makes {} equal to {}. The closest it can get is {}",
    "{} lleva un dato, pero no hay ninguna incógnita. Escribe ? en el valor que buscas":
        "{} has a given value, but nothing is unknown. Type ? as the value you are looking for",
    "Hay {} incógnitas ({}), y solo se puede hallar una": "There are {} unknowns ({}), and only one can be found",
    "{}: en continua, un dato no lleva ángulo ni parte imaginaria":
        "{}: in DC, a given value has no angle or imaginary part",
    "{}: un valor eficaz no puede ser negativo": "{}: an RMS value cannot be negative",
    "Para hallar {}, el dato de {} tiene que llevar su ángulo, como 12∠30° [{}]. Solo con el módulo habría infinitas soluciones":
        "To find {}, the given value of {} needs its angle, such as 12∠30° [{}]. With the magnitude alone there would be infinitely many solutions",
    "{} no se puede hallar en continua: su valor no cambia nada":
        "{} cannot be found in DC: its value changes nothing",
    "{} no depende de {}: con ese dato no se puede hallar":
        "{} does not depend on {}: it cannot be found from that value",
    "La incógnita": "The unknown",
    "Cómo se halla la incógnita": "How the unknown is found",
    "Se busca {} con el dato {}. Lo demás no cambia, así que la tensión y la corriente de {} están en una recta, y el dato, en otra. Salen de resolver el circuito dos veces con una fuente en el sitio de {}: a 0, y a 1 con las demás a 0.":
        "We look for {} given {}. Everything else is fixed, so the voltage and the current of {} lie on a straight line, and the given value on another. They come from solving the circuit twice with a source in the place of {}: at 0, and at 1 with the others at 0.",
    "En {}, además:": "At {}, also:",
    "{} es la incógnita: falta un dato, como U_R = 12 [V] en la tensión de un elemento":
        "{} is unknown: a given value is missing, such as U_R = 12 [V] as the voltage of an element",
    "Hay {} datos, y con uno basta para hallar {}": "There are {} given values, and one is enough to find {}",
    "La solución no cumple el dato: no se enseña. Es un fallo de Sextant":
        "The solution does not match the given value, so it is not shown. This is a bug in Sextant",
    "Ninguna impedancia hace que {} sea {}": "No impedance makes {} equal to {}",
    "El dato es {}, y con ese valor sale {}: una diferencia de {}, que cabe en el redondeo del dato.":
        "The given value is {}, and this one gives {}: a difference of {}, within the rounding of the given value.",
    "Se busca {} con el dato {}. Lo demás no cambia, así que el dato depende de {} según una recta, que sale de resolver el circuito dos veces: con {} a 0, y a 1 con las demás fuentes a 0.":
        "We look for {} given {}. Everything else is fixed, so the given value depends on {} along a straight line, which comes from solving the circuit twice: with {} at 0, and at 1 with the other sources at 0.",
    "Se iguala al dato y se despeja:": "Setting it equal to the given value and solving:",
    "Del dato solo se conoce el módulo: al elevarlo al cuadrado sale una ecuación de segundo grado.":
        "Only the magnitude is given: squaring it gives a quadratic equation.",
    "no vale: tiene que ser mayor que 0": "not valid: it must be greater than 0",
    "Las dos valen: con cualquiera de ellas, el circuito entero cumple el dato.":
        "Both are valid: with either of them, the whole circuit matches the given value.",
    "El dato lleva ángulo y sobra información: se toma el valor que más se acerca a él.":
        "The given value has an angle, which is more than needed: the value that comes closest to it is taken.",
    "solución {}": "solution {}",
    "{}: un cable no lleva datos. Pon un amperímetro": "{}: a wire takes no given values. Use an ammeter",
    "{}: al dato {} le falta el nombre, como en {}": "{}: the given value {} needs a name, as in {}",
    "{}: su valor no puede ser la incógnita": "{}: its value cannot be the unknown",
    "Thévenin": "Thévenin",
    "Tensiones, del + al −": "Voltages, from + to −",
    "Corrientes": "Currents",
    "Qué se ve en el dibujo": "What the drawing shows",
    "La otra solución": "Other solution",
    "Enviar a la Hoja": "Send to the Sheet",
    "Circuito": "Circuit",
    "{} no caben": "{} do not fit",
    "✓ Enviado a la Hoja: {} líneas. Allí, Ctrl+R lo resuelve":
        "✓ Sent to the Sheet: {} lines. Ctrl+R solves it there",
    "Sin la carga y equivalente": "Without the load, and equivalent",
    "Entre A y B y equivalente": "Between A and B, and equivalent",
    "Carga, o dos nudos": "Load, or two nodes",
    "Escribe la carga que se quita, como R_1, o dos nudos, como 2, 0. El primero es el +":
        "Type the load to remove, such as R_1, or two nodes, such as 2, 0. The first one is the +",
    "Guardar la solución en LaTeX": "Save the solution as LaTeX",
    "El circuito, los resultados y los pasos; y el equivalente, si lo has calculado.\nFragmento: para incluirlo con \\input en tu documento.\nDocumento completo: listo para compilar.":
        "The circuit, the results and the steps, plus the equivalent if you have found it.\nFragment: to include it with \\input in your document.\nFull document: ready to compile.",
    "Lo que sigue es de la solución {}. Con n se ve la otra.":
        "What follows is solution {}. Press n to see the other one.",
    "No se ha guardado: {}": "Not saved: {}",
    "Dibujo: {}": "Drawing: {}",
    "-resuelto": "-solved",
    "circuito": "circuit",
    # Columnas
    "Las columnas no tienen los mismos datos: una tiene {} y la otra, {}":
        "The columns do not have the same number of values: one has {} and the other, {}",
    "Una columna [1, 2] no se opera con una matriz: escribe las dos como matrices, [1; 2]":
        "A column [1, 2] does not work with a matrix: write both as matrices, [1; 2]",
    "Una lista de listas no se opera: para una matriz, separa las filas con punto y coma, [1 2; 3 4]":
        "A list of lists cannot be used in an operation: for a matrix, separate the rows with a semicolon, [1 2; 3 4]",
    "Una columna solo se opera con números o con otra columna":
        "A column only works with numbers or with another column",
    "A la columna le falta el dato de estas filas: {} (de {}). Así no se puede calcular {}; describir(...) usa los que hay":
        "The column has no value in these rows: {} (of {}). {} cannot be calculated like that; describe(...) uses "
        "the ones there are",
    "Filas sin dato, que no cuentan: {} ({} de {})": "Rows without a value, left out: {} ({} of {})",
    "A {}({}) le falta el dato en las filas {}, y {} sí lo tiene": "{}({}) has no value in rows {}, but {} does",
    "A la columna le falta el dato [{}]": "The column has no value [{}]",
    "con columnas no se despeja: escribe la cuenta, como R = V/I":
        "columns cannot be solved for: write the calculation, such as R = V/I",
    "Hace falta al menos un dato": "At least one value is needed",
    "Media de una columna, con su unidad": "Mean of a column, with its unit",
    "Desviación típica muestral (n − 1) de una columna, con su unidad":
        "Sample standard deviation (n − 1) of a column, with its unit",
    "Con incertidumbre: {}": "With uncertainty: {}",
    "Sin unidad, porque no se entiende o falta: {}": "Without a unit, because it is missing or not understood: {}",
    "En una columna, los datos van con comas y la incertidumbre es un número o una lista: V = [1.02, 2.05] ± 0.02 [V]":
        "In a column, the values are separated by commas and the uncertainty is a number or a list: "
        "V = [1.02, 2.05] ± 0.02 [V]",
    "La columna tiene {} datos y su incertidumbre, {}: debe haber una por dato, o una sola para todos":
        "The column has {} values and its uncertainty has {}: there must be one per value, or a single one for all",
    "Tabla con los datos de varias columnas, su unidad y su ±: tabla_datos(V, I, V/I, cifras=2)":
        "Table with the data of several columns, their unit and their ±: data_table(V, I, V/I, digits=2)",
    "Gráfica 2D de y(x), 3D de z(x, y) o de datos: plot(sin(x), (x, 0, 2*pi)), plot(I, V); file=\"g.pdf\" la exporta":
        "2D plot of y(x), 3D plot of z(x, y) or data plot: plot(sin(x), (x, 0, 2*pi)), plot(I, V); file=\"g.pdf\" exports it",
    "Incertidumbre del aparato, igual en toda la columna: V = [1.02, 2.05] ± 0.02 ± comun(0.01) [V]":
        "Instrument uncertainty, shared by the whole column: V = [1.02, 2.05] ± 0.02 ± common(0.01) [V]",
    "Para dibujar datos hacen falta dos columnas, x e y: plot(I, V)": "Plotting data takes two columns, x and y: plot(I, V)",
    "Para ponderar, y tiene que llevar su ±: V = [1.02, 2.05] ± 0.02 [V]. Si es una cuenta, dale antes un nombre: R = V/I":
        "To weight the fit, y must have its ±: V = [1.02, 2.05] ± 0.02 [V]. If it is a calculation, name it first: R = V/I",
    "Para ponderar, la incertidumbre de cada lectura no puede ser 0 (la de comun(...) no cuenta)":
        "To weight the fit, the uncertainty of each reading cannot be 0 (the one in common(...) does not count)",
    "tabla_datos necesita columnas: tabla_datos(V, I)": "data_table takes columns: data_table(V, I)",
    "La incertidumbre se enseña con 1 o 2 cifras: cifras=2": "The uncertainty is shown with 1 or 2 digits: digits=2",
    "columna {}": "column {}",
    "valor ± error típico": "value ± standard error",
    "± de las barras": "± from the bars",
    "En la ecuación, x va en {} e y, en {}": "In the equation, x is in {} and y in {}",
    "Ponderado con 1/u²: u es la incertidumbre de cada lectura de y (ni la de x ni la del aparato)":
        "Weighted with 1/u²: u is the uncertainty of each y reading (not that of x or of the instrument)",
    "Sin ponderar: todos los puntos cuentan igual, lleven la barra que lleven":
        "Not weighted: every point counts the same, whatever its error bar",
    "El error típico sale de la dispersión de los puntos; «± de las barras», de propagar los ± de los datos":
        "The standard error comes from the scatter of the points; “± from the bars”, from propagating the ± of the data",
    "Tabla de datos: {} filas": "Data table: {} rows",
    "este ± sale de propagar las barras de error; el error típico de la dispersión es {} ({})":
        "this ± comes from propagating the error bars; the standard error from the scatter is {} ({})",
    "Sin el ± de {}: dale antes un nombre, como R = V/I": "Without the ± of {}: name it first, like R = V/I",
    "El ± de cada coeficiente de la ecuación es el mayor de los dos":
        "The ± of each coefficient of the equation is the larger of the two",
    "es un ajuste: usa {} o {}, o guarda antes un parámetro en la hoja, como m = {}.m":
        "is a fit: use {} or {}, or first save a parameter in the sheet, like m = {}.m",
    "sin exportar":
        "not exported",
    "se exportó con otra versión, otro idioma, otras cifras u otro separador decimal":
        "exported with another version, language, number of digits or decimal mark",
    "Generado por Sextant {}. No lo cambies a mano: cambia la hoja y vuelve a exportar":
        "Generated by Sextant {}. Do not edit it by hand: change the sheet and export again",
    "En el preámbulo, después de tus paquetes: {}":
        "In the preamble, after your packages: {}",
    "No existe la carpeta {}":
        "There is no folder {}",
    "No hay ninguna hoja .sx en {}":
        "There are no .sx sheets in {}",
    "ha cambiado":
        "has changed",
    "no se puede leer":
        "cannot be read",
    "falta {}":
        "{} is missing",
    "{} no es la que se exportó":
        "{} is not the one that was exported",
    "{} no es de Sextant o se ha cambiado a mano, y se perdería lo que tiene":
        "{} is not from Sextant or has been edited by hand, and its contents would be lost",
    "LaTeX no admite ese nombre de archivo: quítale los símbolos y los espacios de más":
        "LaTeX does not accept that file name: remove the symbols and the extra spaces",
    "Sale de {}, exportada el {}":
        "From {}, exported on {}",
    "no es un número suelto. Guarda antes en la hoja lo que quieras citar, como h1 = {}.h o V1 = {}[0]":
        "is not a single number. First save in the sheet what you want to cite, like h1 = {}.h or V1 = {}[0]",
    "«{}» es una tabla o una gráfica, y se llaman igual las líneas {} y {}: cambia uno de los dos nombres":
        "“{}” is a table or a plot, and lines {} and {} have the same name: change one of the two",
    "se ha cambiado a mano":
        "has been edited by hand",
    "ya no está en la carpeta":
        "is no longer in the folder",
    "es una gráfica: usa {}":
        "is a plot: use {}",
    "es una tabla: usa {}":
        "is a table: use {}",
    "su gráfica {} se llama igual que otra de {}: cambia el nombre de una hoja":
        "its plot {} has the same name as one from {}: rename one of the sheets",
    "ya existe {}, que no es de esta hoja. Bórralo o usa --force":
        "{} already exists and is not from this sheet. Delete it or use --force",
    "dos gráficas se llaman igual: {}":
        "two plots have the same name: {}",
    "No sé de qué hoja es «{}». Pon antes {}, o la hoja delante: {}":
        "Which sheet is “{}” from? Put {} before it, or the sheet in front: {}",
    "No hay ninguna hoja «{}» en sextant.tex. Mira el nombre del archivo y vuelve a exportar":
        "There is no sheet “{}” in sextant.tex. Check the name of the file and export again",
    "La hoja «{}» está dos veces: sextant.tex se incluye dos veces, u otra carpeta tiene una hoja que se llama igual":
        "The sheet “{}” is there twice: sextant.tex is included twice, or another folder has a sheet with the same name",
    "La hoja «{}» no tiene «{}». Mira cómo se llama en la hoja y vuelve a exportar":
        "The sheet “{}” has no “{}”. Check its name in the sheet and export again",
    "«{}», de la hoja «{}», {}":
        "“{}”, from the sheet “{}”, {}",
    "«{}», de la hoja «{}», no tiene incertidumbre":
        "“{}”, from the sheet “{}”, has no uncertainty",
    "«{}», de la hoja «{}», no tiene unidad":
        "“{}”, from the sheet “{}”, has no unit",
    "«{}», de la hoja «{}», no es un ajuste, y no tiene ecuación":
        "“{}”, from the sheet “{}”, is not a fit, so it has no equation",
    "«{}», de la hoja «{}», no es una tabla":
        "“{}”, from the sheet “{}”, is not a table",
    "«{}», de la hoja «{}», no es una gráfica":
        "“{}”, from the sheet “{}”, is not a plot",
    "No se encuentra la gráfica {}. Di una vez en qué carpeta está, desde tu documento principal: {}":
        "The plot {} was not found. Say once which folder it is in, from your main document: {}",
    "«{}», de la hoja «{}», no se puede escribir con esas cifras: valen 1 o 2 si lleva ±, y de 1 a 6 si no":
        "“{}”, from the sheet “{}”, cannot be written with those digits: use 1 or 2 if it has a ±, and 1 to 6 if not",
    "No existe la opción «{}». Valen {}":
        "There is no option “{}”. Use {}",
    "valor, u, unidad, cifras=2, ecuacion":
        "value, u, unit, digits=2, equation",
    "\\sxhoja":
        "\\sxsheet",
    "\\sxcarpeta":
        "\\sxfolder",
    "\\sxtabla":
        "\\sxtable",
    "\\sxgrafica":
        "\\sxplot",
    "\\sx[ecuacion]":
        "\\sx[equation]",
    "https://dacongan.github.io/sextant/informe/":
        "https://dacongan.github.io/sextant/en/report/",
    "Carpeta con las hojas .sx.":
        "Folder with the .sx sheets.",
    "Solo mira qué hojas han cambiado: no escribe nada.":
        "Only looks at which sheets have changed: writes nothing.",
    "Exporta todas, y sobrescribe lo que se haya cambiado a mano.":
        "Exports them all, and overwrites what was edited by hand.",
    "Exporta los valores, las tablas y las gráficas de una carpeta de hojas, para citarlos en LaTeX.":
        "Exports the values, tables and plots of a folder of sheets, to cite them in LaTeX.",
    "Todo está al día":
        "Everything is up to date",
    "Con --force se sobrescribe.":
        "With --force it is overwritten.",
    "Exportadas a {}: {}":
        "Exported to {}: {}",
    "Sin cambios: {}":
        "Unchanged: {}",
    "Quitadas, porque ya no están: {}":
        "Removed, because they are gone: {}",
    "[red]Error:[/red] {} no se ha exportado, y se queda como estaba: {}":
        "[red]Error:[/red] {} was not exported, and stays as it was: {}",
    "Ejemplos:\n\n  sextant informe hojas/           exporta a hojas/sextant.tex las hojas que han cambiado\n\n  sextant informe hojas/ --check   dice cuáles han cambiado sin exportar, y no escribe nada\n\nEn tu documento, {} en el preámbulo. Después de {}, {} escribe el valor de P de motor.sx.":
        "Examples:\n\n  sextant report sheets/           exports to sheets/sextant.tex the sheets that have changed\n\n  sextant report sheets/ --check   says which have changed and are not exported, and writes nothing\n\nIn your document, {} in the preamble. After {}, {} writes the value of P from motor.sx.",
    "ecuación": "equation",
    # Secciones
    "Secciones": "Sections",
    "rectangulo(12 [cm], 1 [cm]), perfil('IPE 300')…": "rectangle(12 [cm], 1 [cm]), profile('IPE 300')…",
    "alma: 7.1 [mm]": "web: 7.1 [mm]",
    "alas: 10.7 [mm]": "flanges: 10.7 [mm]",
    "radio de acuerdo: 15 [mm]": "fillet radius: 15 [mm]",
    "grados, antihorario: 180": "degrees, counterclockwise: 180",
    "True: quita material": "True: takes material away",
    "otro CSV de perfiles": "another CSV of profiles",
    "la {} de su centroide: 15 [cm]": "the {} of its centroid: 15 [cm]",
    "seccion(rectangulo(12 [cm], 1 [cm]), rectangulo(0.5 [cm], 19 [cm]))":
        "section(rectangle(12 [cm], 1 [cm]), rectangle(0.5 [cm], 19 [cm]))",
    "rectangulo(12 [cm], 1 [cm])": "rectangle(12 [cm], 1 [cm])",
    "circulo(10 [cm])": "circle(10 [cm])",
    "tubo(10 [cm], 5 [mm])": "tube(10 [cm], 5 [mm])",
    "triangulo(6 [cm], 9 [cm])": "triangle(6 [cm], 9 [cm])",
    "poligono([0 0; 5 0; 0 8] [cm])": "polygon([0 0; 5 0; 0 8] [cm])",
    "perfil_I(300 [mm], 150 [mm], 7.1 [mm], 10.7 [mm], 15 [mm])":
        "profile_I(300 [mm], 150 [mm], 7.1 [mm], 10.7 [mm], 15 [mm])",
    "perfil_U(180 [mm], 70 [mm], 8 [mm], 11 [mm], 11 [mm])": "profile_U(180 [mm], 70 [mm], 8 [mm], 11 [mm], 11 [mm])",
    "perfil('IPE 300')": "profile('IPE 300')",
    "rectangulo(16 [cm], 26 [cm], y=15 [cm], hueco=True)": "rectangle(16 [cm], 26 [cm], y=15 [cm], hole=True)",
    "nombre,tipo,h,b,tw,tf,r": "name,type,h,b,tw,tf,r",
    "rectángulo {}": "rectangle {}",
    "círculo Ø{}": "circle Ø{}",
    "tubo Ø{}": "tube Ø{}",
    "triángulo {}": "triangle {}",
    "Las esquinas van en una matriz con dos columnas, x e y, y su unidad. Se escribe así: {}":
        "The corners go in a matrix with two columns, x and y, and its unit. Write it like this: {}",
    "polígono de {} lados": "polygon with {} sides",
    "perfil I {}": "I profile {}",
    "perfil U {}": "U profile {}",
    "{} tiene que ser mayor que 0": "{} must be greater than 0",
    "El espesor del tubo tiene que ser menor que su radio": "The wall of the tube must be thinner than its radius",
    "Ese polígono no encierra ningún área": "That polygon does not enclose any area",
    "Las medidas del perfil no casan: van en este orden, h, b, tw (alma), tf (alas) y r. Se escribe así: {}":
        "The sizes of the profile do not fit together: they go in this order, h, b, tw (web), tf (flanges) and r. Write it like this: {}",
    "A {} le faltan columnas. La primera línea tiene que ser: {}":
        "{} lacks some columns. Its first line must be: {}",
    "No tienes un CSV de perfiles. Créalo en {}, con las medidas en mm y esta primera línea: {}. O escribe las medidas: {}":
        "You have no CSV of profiles. Create it at {}, with the sizes in mm and this first line: {}. Or write the sizes: {}",
    "No existe el archivo {}": "The file {} does not exist",
    "«{}» no está en {}. Tiene {} perfiles: {}": "\"{}\" is not in {}. It has {} profiles: {}",
    "Pon al menos una pieza. Se escribe así: {}": "Give at least one piece. Write it like this: {}",
    "Una sección no puede ser solo huecos": "A section cannot be made of holes only",
    "La altura y se mide desde arriba y va de 0 a {}": "The height y is measured from the top and goes from 0 to {}",
    "Cada esquina": "Each corner",
    "La fila de {} en {} no se entiende: el tipo es I o U, y h, b, tw, tf y r van en mm":
        "The row of {} in {} is not understood: the type is I or U, and h, b, tw, tf and r go in mm",
    "El dato {} no es una pieza (rectangulo, circulo, tubo, triangulo, poligono o perfil). Se escribe así: {}":
        "Argument {} is not a piece (rectangle, circle, tube, triangle, polygon or profile). Write it like this: {}",
    "El giro": "The rotation",
    "El contorno del polígono se cruza a sí mismo: pon las esquinas en orden":
        "The outline of the polygon crosses itself: give the corners in order",
    "perfiles.csv": "profiles.csv",
    "Di a qué altura está el centro del hueco, desde arriba. Se escribe así: {}":
        "Say at what height the centre of the hole is, from the top. Write it like this: {}",
    "Las piezas {} y {} se pisan a {} del borde de arriba: ahí el material contaría dos veces":
        "Pieces {} and {} overlap at {} from the top edge: the material there would count twice",
    "El hueco {} se sale del material a {} del borde de arriba":
        "Hole {} goes outside the material at {} from the top edge",
    "s.Q(5 [cm])": "s.Q(5 [cm])",
    "desde arriba": "from the top",
    "z a la derecha, y hacia arriba": "z to the right, y upwards",
    "I_zy no es 0: los ejes z e y no son los principales, y σ = M·y/I_z no vale tal cual (flexión esviada)":
        "I_zy is not 0: z and y are not the principal axes, and σ = M·y/I_z does not hold as it is (unsymmetrical bending)",
    "{} tiene las alas inclinadas y aquí se calcula con alas de espesor constante: frente a las tablas, A sale en torno "
    "a un 2 % por encima, I_z un 3 % e I_y entre un 15 y un 18 %. Para el eje débil o el pandeo, usa la I_y de la tabla":
        "{} has tapered flanges and here it is calculated with flanges of constant thickness: against the tables, A comes out "
        "about 2 % above, I_z 3 % and I_y between 15 and 18 %. For the weak axis or buckling, use the I_y from the table",
    "No se sabe si {} tiene las alas inclinadas: se calcula con alas de espesor constante, como en un IPE o un HE. "
    "Si es un IPN o un UPN, I_y sale entre un 15 y un 18 % por encima de la de las tablas":
        "It is not known whether {} has tapered flanges: it is calculated with flanges of constant thickness, as in an IPE or "
        "an HE. If it is an IPN or a UPN, I_y comes out between 15 and 18 % above the one in the tables",
    "Hay una pieza por encima de y = 0: todo se mide desde el borde de arriba de la sección":
        "There is a piece above y = 0: everything is measured from the top edge of the section",
    "pieza: {} · A = {} · va dentro de {}": "piece: {} · A = {} · it goes inside {}",
    "sección de {} piezas": "section of {} pieces",
    "sección: {}": "section: {}",
    "b = {} justo encima y {} justo debajo": "b = {} just above and {} just below",
    "en el eje neutro, a {} de arriba": "at the neutral axis, {} from the top",
    "a {} de arriba": "{} from the top",
    "seccion(…)": "section(…)",
    "pieza": "piece",
    "la parte de encima: A* = {}, con su centroide a {} del eje neutro":
        "the part above: A* = {}, with its centroid {} from the neutral axis",
    "hueco: {}": "hole: {}",
    "{}° del eje z al de I₁, antihorario": "{}° from the z axis to that of I₁, counterclockwise",
    "I propio": "own I",
    "arriba": "top",
    "abajo": "bottom",
    "encima": "above",
    "debajo": "below",
    "Sección de una o varias piezas: área, centroide, inercias con Steiner, módulos resistentes y Q":
        "Section of one or more pieces: area, centroid, second moments with Steiner, section moduli and Q",
    "Pieza de una sección: rectángulo de base b y altura h": "Piece of a section: rectangle of width b and height h",
    "Pieza de una sección: círculo de diámetro d": "Piece of a section: circle of diameter d",
    "Pieza de una sección: tubo de diámetro exterior d y espesor t":
        "Piece of a section: tube of outer diameter d and wall t",
    "Pieza de una sección: triángulo isósceles con la base b abajo y altura h":
        "Piece of a section: isosceles triangle with base b at the bottom and height h",
    "Pieza de una sección: polígono por sus esquinas [x y; x y; ...], con la y hacia abajo":
        "Piece of a section: polygon by its corners [x y; x y; ...], with y downwards",
    "Pieza de una sección: perfil en doble T (canto h, ancho b, alma tw, alas tf, radio de acuerdo r)":
        "Piece of a section: I profile (depth h, width b, web tw, flanges tf, fillet radius r)",
    "Pieza de una sección: perfil en U, puesto como la letra (canto h, ancho b, alma tw, alas tf, radio r)":
        "Piece of a section: channel, placed like the letter U (depth h, width b, web tw, flanges tf, radius r)",
    "Pieza de una sección: un perfil de tu CSV de perfiles, por su nombre: perfil('IPE 300')":
        "Piece of a section: a profile from your CSV of profiles, by its name: profile('IPE 300')",

    # Vigas
    "Opcional, para dibujar la viga y sus diagramas con las macros de resistencia_macros.sty:":
        "Optional, to draw the beam and its diagrams with the macros of resistencia_macros.sty:",
    "apoyo(0 [m]), apoyo(8 [m]), carga(20 [kN], 4 [m])": "support(0 [m]), support(8 [m]), load(20 [kN], 4 [m])",
    "s, el resultado de seccion": "s, the result of section",
    "True: fijo; False: deslizante": "True: pinned; False: roller",
    "grados desde la vertical: 30": "degrees from the vertical: 30",
    "solo si es trapecial: 12 [kN/m]": "only if trapezoidal: 12 [kN/m]",
    "Vigas": "Beams",
    "viga(8 [m], apoyo(0 [m]), apoyo(8 [m]), carga(20 [kN], 4 [m]))":
        "beam(8 [m], support(0 [m]), support(8 [m]), load(20 [kN], 4 [m]))",
    "apoyo(8 [m])": "support(8 [m])",
    "empotrado(0 [m])": "fixed(0 [m])",
    "rotula(4 [m])": "hinge(4 [m])",
    "carga(20 [kN], 4 [m])": "load(20 [kN], 4 [m])",
    "repartida(5 [kN/m], 0 [m], 8 [m])": "distributed(5 [kN/m], 0 [m], 8 [m])",
    "momento(12 [kN*m], 3 [m])": "moment(12 [kN*m], 3 [m])",
    "viga(…, seccion=s, E=210 [GPa])": "beam(…, section=s, E=210 [GPa])",
    "La longitud": "The length",
    "{} tiene que ser un número finito": "{} must be a finite number",
    "La viga no tiene cargas. Se escribe así: {}": "The beam has no loads. Write it like this: {}",
    "Hay dos apoyos en x = {}": "There are two supports at x = {}",
    "Hay dos rótulas en x = {}": "There are two hinges at x = {}",
    "La viga no tiene apoyos: se cae. Se escribe así: {}": "The beam has no supports: it falls. Write it like this: {}",
    "La viga es un mecanismo: los apoyos están mal repartidos y un trozo se puede mover. Cada trozo entre rótulas tiene que estar sujeto":
        "The beam is a mechanism: the supports are badly placed and one part can move. Every part between hinges must be held",
    "Todos los apoyos son deslizantes y la viga se puede mover en horizontal: uno tiene que ser fijo":
        "All the supports are rollers and the beam can move horizontally: one must be pinned",
    "La sección tiene que ser el resultado de seccion(…). Se escribe así: {}":
        "The section must be the result of section(…). Write it like this: {}",
    "Falta la sección: sin ella no hay tensiones ni flecha. Se escribe así: {}":
        "The section is missing: without it there are no stresses or deflection. Write it like this: {}",
    "Las cuentas de esta viga no cierran: es un fallo de Sextant, y no de tus datos":
        "The calculation of this beam does not balance: it is a bug in Sextant, not in your data",
    "gamma_M es un número mayor que 0 y va con el límite elástico: sigma_e=275 [MPa], gamma_M=1.05":
        "gamma_M is a number greater than 0 and goes with the yield strength: sigma_e=275 [MPa], gamma_M=1.05",
    "El dato {} no es un vínculo (apoyo, empotrado, rotula) ni una carga (carga, repartida, momento). Se escribe así: {}":
        "Argument {} is neither a constraint (support, fixed, hinge) nor a load (load, distributed, moment). Write it like this: {}",
    "{} está en x = {}, fuera de la viga, que va de 0 a {}": "{} is at x = {}, outside the beam, which goes from 0 to {}",
    "La rótula tiene que estar dentro de la viga, y está en un extremo: x = {}":
        "The hinge must be inside the beam, and it is at one end: x = {}",
    "Hay un momento aplicado justo en la rótula de x = {}: ponlo un poco a un lado, para que se sepa cuál de los dos trozos lo lleva":
        "There is a moment applied right at the hinge at x = {}: place it slightly to one side, so that it is clear which of the two parts takes it",
    "Con un solo apoyo, la viga gira a su alrededor: es un mecanismo. Falta otro apoyo o un empotramiento":
        "With a single support, the beam turns around it: it is a mechanism. Another support or a fixed end is missing",
    "La viga es un mecanismo: con {} rótulas hacen falta {} vínculos verticales y hay {}. Faltan {}":
        "The beam is a mechanism: with {} hinges it needs {} vertical constraints and there are {}. Missing: {}",
    "La viga es un mecanismo: con una rótula hacen falta {} vínculos verticales y hay {}. Faltan {}":
        "The beam is a mechanism: with one hinge it needs {} vertical constraints and there are {}. Missing: {}",
    "x = {} está fuera de la viga, que va de 0 a {}": "x = {} is outside the beam, which goes from 0 to {}",
    "El ángulo": "The angle",
    "carga(20 [kN], 4 [m], angulo=30)": "load(20 [kN], 4 [m], angle=30)",
    "El apoyo": "The support",
    "El empotramiento": "The fixed end",
    "El empotramiento tiene que estar en un extremo de la viga, y está en x = {}":
        "The fixed end must be at one end of the beam, and it is at x = {}",
    "La rótula": "The hinge",
    "La carga repartida de {}": "The distributed load of {}",
    "La carga de {}": "The load of {}",
    "{} tiene que acabar a la derecha de donde empieza: {}": "{} must end to the right of where it starts: {}",
    "El momento de {}": "The moment of {}",
    "v, positiva hacia arriba, y el giro, en sentido antihorario: EI·v″ = M":
        "v is positive upwards, and the slope, counterclockwise: EI·v″ = M",
    "v, positiva hacia abajo, y el giro, en sentido horario: EI·v″ = −M":
        "v is positive downwards, and the slope, clockwise: EI·v″ = −M",
    "{} entre x = {} y {}": "{} between x = {} and {}",
    "hiperestática de grado {}": "statically indeterminate to degree {}",
    "viga de {}, {}": "{} beam, {}",
    "con V máx, {}": "with max V, {}",
    "{} y γ_M = {}: {}": "{} and γ_M = {}: {}",
    "v máx": "max v",
    "(izq.)": "(left)",
    "(der.)": "(right)",
    "para una viga: va dentro de {}": "for a beam: it goes inside {}",
    "en {}": "at {}",
    "en x = {}": "at x = {}",
    "hacia arriba": "upwards",
    "hacia abajo": "downwards",
    "en sentido antihorario": "counterclockwise",
    "en sentido horario": "clockwise",
    "de {} a {}": "from {} to {}",
    "{} en toda la viga": "{} along the whole beam",
    "isostática": "statically determinate",
    "{} ({} en horizontal)": "{} ({} horizontally)",
    "tracciona abajo": "tension at the bottom",
    "tracciona arriba": "tension at the top",
    "en el eje neutro": "at the neutral axis",
    "frente a {}": "against {}",
    "Leyes, con x desde la izquierda": "Internal forces, with x from the left",
    "Seguridad frente al límite elástico": "Safety against yield",
    "Giros y flecha: se integra dos veces, con v = 0 en los apoyos":
        "Slopes and deflection: integrate twice, with v = 0 at the supports",
    "un voladizo": "a cantilever",
    "una viga isostática": "a statically determinate beam",
    "Sobra 1 vínculo: se quita {} y queda {}": "1 redundant constraint: remove {}, which leaves {}",
    "Sobran {} vínculos: se quitan {} y queda {}": "{} redundant constraints: remove {}, which leaves {}",
    "Superposición: lo que se mueven esos puntos con cada carga, y con cada vínculo quitado haciendo 1":
        "Superposition: how much those points move under each load, and with each removed constraint exerting 1",
    "Compatibilidad: con los vínculos puestos, esos puntos no se mueven":
        "Compatibility: with the constraints in place, those points do not move",
    "viga(…)": "beam(…)",
    "{}, a {}° de la vertical": "{}, at {}° from the vertical",
    "horario": "clockwise",
    "antihorario": "counterclockwise",
    "Con momentos, antihorario positivo; M_A es el flector en A":
        "Moments are positive counterclockwise; M_A is the bending moment at A",
    "tramo": "stretch",
    "Tensión normal, en la fibra de {} {}": "Normal stress, {} fibre {}",
    "Tensión tangencial con V máx, {}": "Shear stress with max V, {}",
    "flecha en {}": "deflection at {}",
    "giro en {}": "slope at {}",
    "M = 0 en las rótulas": "M = 0 at the hinges",
    "v = 0 en los apoyos": "v = 0 at the supports",
    "con resistencia_macros.sty": "with resistencia_macros.sty",
    "V máx": "max V",
    "N máx": "max N",
    "σ máx": "max σ",
    "{}, {} ({})": "{}, {} ({})",
    "τ máx": "max τ",
    "M máx +": "max M +",
    "M máx −": "max M −",
    "El axil se reparte como en una barra biempotrada de EA constante":
        "The axial force is shared as in a bar fixed at both ends with constant EA",
    "Equilibrio": "Equilibrium",
    "Flujo rasante en cada unión, con el Q de la parte de encima": "Shear flow at each joint, with the Q of the part above",
    "todas las cargas": "all the loads",
    "M máx": "max M",
    "CARGAS": "LOADS",
    "resultado": "result",
    "tracción": "tension",
    "compresión": "compression",
    "unión de las piezas {} y {}": "joint of pieces {} and {}",
    "flecha": "deflection",
    "giro": "slope",
    "mín": "min",
    "hacia la derecha": "to the right",
    "hacia la izquierda": "to the left",
    "{}; el empotramiento hace un momento {}": "{}; the fixed end exerts a {} moment",
    "rótula": "hinge",
    "Los diagramas son de una sola viga entera: plot(v), con v = viga(…)":
        "The diagrams are for a single whole beam: plot(v), with v = beam(…)",
    "{}×{} cm · sus {} diagramas": "{}×{} cm · its {} diagrams",
    "Viga recta con sus vínculos y cargas: reacciones, N, V y M; con seccion, σ y τ, y con E, giros y flecha":
        "Straight beam with its constraints and loads: reactions, N, V and M; with section, σ and τ, and with E, slopes and deflection",
    "Vínculo de una viga: apoyo en x. El primero es fijo y los demás, deslizantes; fijo=True lo cambia":
        "Beam constraint: support at x. The first is pinned and the others, rollers; pinned=True changes it",
    "Vínculo de una viga: empotramiento, en uno de sus extremos": "Beam constraint: fixed end",
    "Vínculo de una viga: rótula intermedia, donde M vale 0": "Beam constraint: internal hinge, where M is 0",
    "Carga de una viga: fuerza P hacia abajo en x; con angulo, inclinada esos grados desde la vertical hacia la derecha":
        "Beam load: force P downwards at x; with angle, tilted that many degrees from the vertical to the right",
    "Carga de una viga: repartida q hacia abajo, de a hasta b (o en toda la viga); con q2, trapecial de q a q2":
        "Beam load: distributed q downwards, from a to b (or along the whole beam); with q2, trapezoidal from q to q2",
    "Carga de una viga: momento M aplicado en x, positivo en sentido horario":
        "Beam load: moment M applied at x, positive clockwise",

    # Tensiones
    "Tensiones": "Stresses",
    "Círculo de Mohr: tensiones principales, τ máxima, Von Mises y Tresca con σ_x, σ_y y τ_xy (+ si sube en la cara derecha)":
        "Mohr's circle: principal stresses, maximum τ, Von Mises and Tresca from σ_x, σ_y and τ_xy (+ if it points up on the right face)",
    "80 [MPa], + si es tracción": "80 [MPa], + in tension",
    "30 [MPa], + si sube en la cara derecha": "30 [MPa], + if up on the right face",
    "v.mohr(3 [m], 5 [cm]), con y desde arriba; o v.mohr(), el punto con mayor Von Mises":
        "v.mohr(3 [m], 5 [cm]), with y from the top; or v.mohr(), the point with the largest Von Mises stress",
    "Faltan datos del punto: {}": "The point needs more data: {}",
    "A esa altura las piezas solo se tocan en un punto: no hay ancho que resista el cortante":
        "At that height the pieces only touch at a point: there is no width to carry the shear",
    "El círculo es de un solo estado: plot(m), con m = mohr(…). Si el punto tiene dos, plot(m.encima) o plot(m.izquierda)":
        "The circle is for a single state: plot(m), with m = mohr(…). If the point has two, plot(m.above) or plot(m.left)",
    "y, desde el centroide y hacia arriba; V positivo baja por la cara derecha, al revés que τ_xy":
        "y, upwards from the centroid; positive V points down on the right face, opposite to τ_xy",
    "X, la cara derecha; Y, la de arriba": "X, the right face; Y, the top one",
    "τ, hacia arriba si gira la pieza en sentido horario:": "τ, upwards if it turns the element clockwise:",
    "girar φ en la pieza es girar 2φ en el círculo, en el mismo sentido": "turning φ on the element is turning 2φ on the circle, in the same direction",
    "justo encima": "just above",
    "justo debajo": "just below",
    "justo a la izquierda": "just to the left",
    "justo a la derecha": "just to the right",
    "fuera del plano: {} frente a la tercera principal, que vale 0": "out of plane: {} against the third principal stress, which is 0",
    "izquierda": "left",
    "derecha": "right",
    "{} estados en ese punto · el mayor σ_VM = {}": "{} states at that point · the largest σ_VM = {}",
    "sube en la cara derecha": "up on the right face",
    "baja en la cara derecha": "down on the right face",
    "El punto, {}": "The point, {}",
    "El punto con mayor Von Mises, {}": "The point with the largest Von Mises stress, {}",
    "σ_VM máx": "max σ_VM",
    "máx": "max",
    "plano": "plane",
    "como está": "as given",
    "girado {}": "turned {}",
    "igual, a cualquier ángulo": "the same at any angle",
    "hacia la derecha de la normal": "to the right of the normal",
    "hacia la izquierda de la normal": "to the left of the normal",
    "plano a {}": "plane at {}",
    "planos {} y {}": "planes {} and {}",
    "ejes {} y {}": "axes {} and {}",
    "en el convenio de τ_xy, {}": "in the τ_xy convention, {}",
    "τ máx absoluta": "absolute max τ",
    "τ máx en el plano": "in-plane max τ",
    "τ en el plano = {}": "in-plane τ = {}",
    "Tresca: 2·τ máx absoluta": "Tresca: 2·absolute max τ",
    "a {} del eje x": "at {} from the x axis",
    "a {} y {} del eje x": "at {} and {} from the x axis",
    "en todas las direcciones": "in every direction",
    "la misma": "the same",
    "Centro y radio del círculo": "Centre and radius of the circle",
    "Tensiones principales": "Principal stresses",
    "El círculo es un punto: todas las direcciones son principales y en ningún plano del papel hay τ":
        "The circle is a point: every direction is principal and no in-plane cut has τ",
    "Dirección de σ₁, desde el eje x y en sentido antihorario": "Direction of σ₁, counterclockwise from the x axis",
    "σ_x = σ_y: X está justo encima o debajo del centro": "σ_x = σ_y: X is right above or below the centre",
    "σ_x < σ_y: el ángulo es el del otro cuadrante": "σ_x < σ_y: the angle is the one in the other quadrant",
    "Tensión tangencial máxima, contando con que la tercera principal vale 0": "Maximum shear stress, given that the third principal stress is 0",
    "Tensiones equivalentes: Von Mises y Tresca": "Equivalent stresses: Von Mises and Tresca",
    "Cada uno, con su círculo y sus pasos: m.{}": "Each one, with its circle and its steps: m.{}",
    "círculo de Mohr": "Mohr's circle",
    "{}×{} cm · a escala": "{}×{} cm · to scale",

    # Pandeo
    "Pandeo": "Buckling",
    "Pandeo de una barra comprimida: esbeltez, carga crítica de Euler, Johnson-Ostenfeld y, con curva='a', Eurocódigo 3":
        "Buckling of a compressed bar: slenderness, Euler critical load, Johnson-Ostenfeld and, with curve='a', Eurocode 3",
    "4 [m]; o uno por plano: (6 [m], 3 [m])": "4 [m]; or one per plane: (6 [m], 3 [m])",
    "0.7; o uno por plano: (1, 0.5)": "0.7; or one per plane: (1, 0.5)",
    "'empotrada-libre', 'biarticulada'…": "'fixed-free', 'pinned-pinned'…",
    "Eurocódigo 3: 'a'; o una por plano: ('b', 'c')": "Eurocode 3: 'a'; or one per plane: ('b', 'c')",
    "pandeo(s, 4 [m], 210 [GPa], 275 [MPa], apoyos='empotrada-libre'), con s = seccion(…)":
        "buckling(s, 4 [m], 210 [GPa], 275 [MPa], supports='fixed-free'), with s = section(…)",
    "'empotrada-libre' (β = 2), 'biarticulada' (1), 'empotrada-articulada' (0.7) y 'biempotrada' (0.5)":
        "'fixed-free' (β = 2), 'pinned-pinned' (1), 'fixed-pinned' (0.7) and 'fixed-fixed' (0.5)",
    "Un dato distinto en cada plano va por parejas: (el del plano xy, el del plano xz)":
        "A value that differs between planes goes as a pair: (the one for plane xy, the one for plane xz)",
    "No conozco los apoyos «{}». Son {}": "Unknown supports “{}”. They are {}",
    "beta es un número mayor que 0. Por su nombre, apoyos=: {}": "beta is a number greater than 0. By name, supports=: {}",
    "No conozco la curva «{}»: son a0, a, b, c y d. Se elige con la tabla 6.2 del Eurocódigo 3":
        "Unknown curve “{}”: they are a0, a, b, c and d. It is chosen with table 6.2 of Eurocode 3",
    "Pon beta o apoyos, pero no los dos": "Give beta or supports, but not both",
    "La curva es de una sola barra: plot(p), con p = pandeo(…)": "The curve is for a single bar: plot(p), with p = buckling(…)",
    "Los ejes principales están girados y los datos cambian de un plano a otro: se ha tomado lo más desfavorable en los dos, del lado de la seguridad":
        "The principal axes are rotated and the data differ between planes: the worst case has been used for both, on the safe side",
    "Solo pandeo por flexión: no mira el pandeo por torsión ni la abolladura de las chapas":
        "Flexural buckling only: it does not check torsional buckling or plate buckling",
    "Euler y Johnson-Ostenfeld": "Euler and Johnson-Ostenfeld",
    "Eurocódigo 3, curva {}, sin γ_M1": "Eurocode 3, curve {}, without γ_M1",
    "λ_lím": "λ_lim",
    "√2·λ_lím": "√2·λ_lim",
    "lím": "lim",
    "la barra": "the bar",
    "eje {}": "axis {}",
    "plano {}": "plane {}",
    "eje principal {}": "principal axis {}",
    "plano {}, alrededor del eje {}": "plane {}, about axis {}",
    "los dos planos, igual": "both planes alike",
    "los dos planos": "both planes",
    "los dos": "both",
    "pandeo: P_c = {} · {}": "buckling: P_c = {} · {}",
    "vale Euler": "Euler is valid",
    "donde σ_E = σ_e": "where σ_E = σ_e",
    "donde σ_E = σ_e/2: desde ahí vale Euler": "where σ_E = σ_e/2: Euler is valid from there on",
    "carga crítica de Euler": "Euler critical load",
    "la carga con la que pandea": "the load at which it buckles",
    "P_c con λ_lím": "P_c with λ_lim",
    "n con λ_lím": "n with λ_lim",
    "con el criterio de los problemas: Euler vale si λ ≥ λ_lím": "with the exercise criterion: Euler is valid if λ ≥ λ_lim",
    "P_cr/N, con el criterio de los problemas": "P_cr/N, with the exercise criterion",
    "P_c/N, con N = {}": "P_c/N, with N = {}",
    "Eurocódigo 3, curva {}: {}": "Eurocode 3, curve {}: {}",
    "con γ_M1 = {}": "with γ_M1 = {}",
    "Pandeo, igual en los dos planos": "Buckling, alike in both planes",
    "Pandeo alrededor del {}": "Buckling about {}",
    "Pandeo en el {}": "Buckling in {}",
    "Tensión crítica": "Critical stress",
    "σ_E ≤ σ_e/2: vale Euler": "σ_E ≤ σ_e/2: Euler is valid",
    "σ_E > σ_e/2: Euler no vale y se usa Johnson-Ostenfeld": "σ_E > σ_e/2: Euler is not valid and Johnson-Ostenfeld is used",
    "λ está entre λ_lím y √2·λ_lím. En clase se ha usado de las dos maneras: con el límite de los problemas, λ ≥ λ_lím, Euler vale y P_c = P_cr = {}":
        "λ is between λ_lim and √2·λ_lim. Both ways have been used in class: with the exercise limit, λ ≥ λ_lim, Euler is valid and P_c = P_cr = {}",
    "Seguridad a pandeo": "Safety against buckling",
    "λ̄ ≤ 0.2: no hay reducción": "λ̄ ≤ 0.2: no reduction",
    "Eurocódigo 3 (EN 1993-1-1:2005, 6.3.1), {}: curva {}, α = {}": "Eurocode 3 (EN 1993-1-1:2005, 6.3.1), {}: curve {}, α = {}",

    # Estructuras (sextant latex viga.sxe)
    "Archivo .sx de una hoja o .sxe de una estructura.": ".sx file of a sheet or .sxe file of a structure.",
    "Solo una estructura: con las macros de sextant_estructuras.sty, que se copia al lado.":
        "Structures only: with the macros of sextant_estructuras.sty, which is copied next to it.",
    "[red]Error:[/red] --macros solo vale con una estructura, un archivo .sxe":
        "[red]Error:[/red] --macros only works with a structure, an .sxe file",
    "No se ha escrito nada.": "Nothing has been written.",
    "Ya hay un {} distinto en {}. ¿Lo cambio por el de Sextant?":
        "There is already a different {} in {}. Replace it with the one from Sextant?",
    "está dañado o no es una estructura de Sextant": "is damaged or is not a Sextant structure",
    "Ejes globales": "Global axes",
    "Ejes de cada barra": "Axes of each bar",
    "Esfuerzos positivos": "Internal forces (+)",
    "Líneas de guía": "Guide lines",
    "Barras": "Bars",
    "Cotas": "Dimensions",
    "Cargas repartidas": "Distributed loads",
    "Apoyos y rótulas": "Supports and hinges",
    "Fuerzas y momentos": "Forces and moments",
    "Ángulos": "Angles",
    "Criterio de signos": "Sign convention",
    "Tu preámbulo necesita, con {} en la misma carpeta:": "Your preamble needs, with {} in the same folder:",
    "Tu preámbulo necesita:": "Your preamble needs:",
    "Fuerzas y reacciones": "Forces and reactions",
    "hacia $X$ y hacia $Y$": "towards $X$ and towards $Y$",
    "Momentos": "Moments",
    "antihorarios": "anticlockwise",
    "Axil {}": "Axial {}",
    "Cortante {}": "Shear {}",
    "gira la rebanada en sentido horario": "turns the slice clockwise",
    "Flector {}": "Bending {}",
    "tracciona la fibra del lado {}": "tension in the fibre on the {} side",
    "Estructura generada por Sextant {}": "Structure generated by Sextant {}",
    "ya existe {}": "{} already exists",
    "ya hay un {} distinto en {}": "there is already a different {} in {}",
    "hacia {} (abajo, en una viga)": "towards {} (down, on a beam)",
    "Escala del dibujo: {}": "Scale of the drawing: {}",
    "La escala «{}» no se entiende. Escríbela como 1 cm = 2 m": "The scale “{}” is not understood. Write it as 1 cm = 2 m",
    "barra": "bar",
    "tirante": "tie",
    "arco de circunferencia": "circular arch",
    "arco parabólico": "parabolic arch",
    "apoyo fijo": "pinned support",
    "apoyo móvil": "roller support",
    "empotramiento": "fixed support",
    "fuerza": "force",
    "peso": "weight",
    "momento": "moment",
    "carga repartida": "distributed load",
    "cota": "dimension",
    "ángulo": "angle",
    "línea de guía": "guide line",
    "{} «{}»": "{} “{}”",
    "las comillas del comentario no están cerradas": "the quotes of the comment are not closed",
    "La estructura está vacía": "The structure is empty",
    "La notación «{}» no existe: es xz o xy": "The notation “{}” does not exist: it is xz or xy",
    "La estructura no tiene ninguna barra": "The structure has no bars",
    "{}: tiene un número que no vale": "{}: has a number that is not valid",
    "{}: mide menos de {} cm": "{}: is shorter than {} cm",
    "{}: la dirección «{}» no vale: {}": "{}: the direction “{}” is not valid: {}",
    "{}: sus dos extremos tienen que estar a la misma altura. El arco parabólico es simétrico, con la clave en el centro":
        "{}: both ends must be at the same height. The parabolic arch is symmetric, with its crown at the centre",
    "{}: la flecha tiene que ser de 0.1 cm o más. Con menos, es una barra":
        "{}: the rise must be 0.1 cm or more. With less, it is a bar",
    "{}: la flecha es demasiado grande para sus extremos": "{}: the rise is too large for its ends",
    "{}: no toca ninguna barra": "{}: does not touch any bar",
    "{}: se sale de la barra": "{}: runs off the bar",
    "{}: una carga vertical no cabe a lo largo de una barra vertical": "{}: a vertical load does not fit along a vertical bar",
    "no se entiende «{}»": "“{}” is not understood",
    "la unidad va entre corchetes, {} [{}], y el producto, junto: {}{}":
        "the unit goes in brackets, {} [{}], and a product is written together: {}{}",
    "{}: dice {}, pero con la escala {} mide {} {}": "{}: says {}, but with the scale {} it measures {} {}",
    "{}: el nombre de un nudo son letras y números sin tilde, como A, B1 o A'":
        "{}: the name of a node is made of letters and digits without accents, such as A, B1 or A'",
    "{}: abarca entre 1° y 360°": "{}: spans between 1° and 360°",
    "{}: la intensidad va de 0 a 1 en cada extremo, y no puede ser 0 en los dos":
        "{}: the intensity goes from 0 to 1 at each end, and cannot be 0 at both",
    "{}: el alto de la carga va de 0.3 a 5 cm": "{}: the height of the load goes from 0.3 to 5 cm",
    "{}: está en el aire, en el extremo libre de {}. Una rótula une dos barras":
        "{}: is in the air, at the free end of {}. A hinge joins two bars",
    "{}: un tirante solo se carga o se apoya en sus extremos": "{}: a tie is only loaded or supported at its ends",
    "{}: en proyección horizontal, sus extremos no pueden estar en la misma vertical":
        "{}: in horizontal projection, its ends cannot be on the same vertical",
    "{}: sobre un arco, la carga va en proyección horizontal": "{}: on an arch, the load goes in horizontal projection",
    "{}: está encima de otra, {}": "{}: lies on top of another one, {}",
    "{}: no tiene texto. Escríbelo, o ponle una escala al dibujo": "{}: has no text. Write it, or give the drawing a scale",
    "{}: {}": "{}: {}",
    "no conozco la unidad [{}]": "I do not know the unit [{}]",
    "{}: en ese punto ya hay otro, {}": "{}: there is already another one at that point, {}",
    "{}: la letra ya está puesta en {}": "{}: the letter is already used at {}",
    "{}: está en el aire, no toca ninguna barra": "{}: is in the air, it does not touch any bar",
    "{}: está suelto, no toca ninguna barra": "{}: is loose, it does not touch any bar",
    # El editor de estructuras
    "Ejemplos:\n\n"
    "  sextant structures             abre el editor, vacío\n\n"
    "  sextant structures viga.sxe    abre esa estructura (si no existe, se crea al guardar)\n\n"
    "  sextant viga.sxe               lo mismo\n\n"
    "  sextant latex viga.sxe         su código, sin abrir el editor\n\n"
    "Se dibuja con el teclado o el ratón. Ctrl+S guarda, Ctrl+L copia el código TikZ, p abre el PDF\n"
    "y Esc vuelve a la Hoja.":
        "Examples:\n\n"
        "  sextant structures             opens the editor, empty\n\n"
        "  sextant structures beam.sxe    opens that structure (if it does not exist, it is created on saving)\n\n"
        "  sextant beam.sxe               the same\n\n"
        "  sextant latex beam.sxe         its code, without opening the editor\n\n"
        "Draw with the keyboard or the mouse. Ctrl+S saves, Ctrl+L copies the TikZ code, p opens the PDF\n"
        "and Esc goes back to the Sheet.",
    "Editor de estructuras: vigas, pórticos y arcos con sus cargas, en código TikZ.":
        "Structure editor: beams, frames and arches with their loads, as TikZ code.",
    "Archivo .sxe de la estructura.": ".sxe file of the structure.",
    "{}: no tiene giro": "{}: has no rotation",
    "{}: reflejado queda igual": "{}: looks the same when mirrored",
    "{}: no se puede invertir": "{}: cannot be reversed",
    "{}: no tiene otro lado": "{}: has no other side",
    "{}: no tiene dirección": "{}: has no direction",
    "Estructuras": "Structures",
    "Dibujar una viga, un pórtico o un arco y copiar su código TikZ":
        "Draw a beam, a frame or an arch and copy its TikZ code",
    "Sextant se cerró sin guardar esta estructura": "Sextant closed without saving this structure",
    "estructura sin guardar": "unsaved structure",
    "Nudos y apoyos": "Nodes and supports",
    "Cargas": "Loads",
    "Anotaciones": "Annotations",
    "Barra": "Bar",
    "Tirante": "Tie",
    "Arco circular": "Circular arch",
    "Arco parabólico": "Parabolic arch",
    "Letra de un nudo": "Node letter",
    "Rótula": "Hinge",
    "Apoyo fijo": "Pinned support",
    "Apoyo móvil": "Roller support",
    "Empotramiento": "Fixed support",
    "Carga repartida": "Distributed load",
    "Fuerza": "Force",
    "Peso": "Weight",
    "Momento": "Moment",
    "Cota": "Dimension",
    "Línea de guía": "Guide line",
    "Largo, cm": "Length, cm",
    "Abarca °": "Sweep °",
    "Flecha, cm": "Rise, cm",
    "Al inicio": "At start",
    "de 0 a 1": "from 0 to 1",
    "Al final": "At end",
    "Alto, cm": "Height, cm",
    "Separar cm": "Offset, cm",
    "Sitio": "Position",
    "Desde": "From",
    "Hasta": "To",
    "Escala": "Scale",
    "Notación": "Notation",
    "Escribe un punto en centímetros, como (3, 1.5)": "Write a point in centimetres, such as (3, 1.5)",
    "Dibujo": "Drawing",
    "Perpendicular": "Perpendicular",
    "Vertical": "Vertical",
    "En planta": "Projected",
    "Paralela": "Parallel",
    "Lado": "Side",
    "Sentido": "Sense",
    "Leyenda": "Legend",
    "Las que faltan": "The missing ones",
    "El largo tiene que ser mayor que 0": "The length must be greater than 0",
    "Sí": "Yes",
    "No": "No",
    "Otro lado": "Other side",
    "Guardar la estructura en LaTeX": "Save the structure as LaTeX",
    "Empieza por una barra: cógela en la paleta de la derecha y arrastra en el dibujo de un extremo a otro. Después, pon encima los apoyos y las cargas.":
        "Start with a bar: take it from the palette on the right and drag in the drawing from one end to the other. Then put the supports and the loads on it.",
    "estructura.sxe": "structure.sxe",
    "la estructura está vacía": "the structure is empty",
    "La estructura sigue abierta": "The structure is still open",
    "Las cotas que faltan": "The missing dimensions",
    "Dirección de una carga o de una cota": "Direction of a load or a dimension",
    "{} · Clic o Enter: ponerlo en {} · Esc: soltarlo": "{} · Click or Enter: place it at {} · Esc: let go",
    "Se refleja lo que ya está puesto: una barra, una carga o un grupo":
        "Only what is already placed is mirrored: a bar, a load or a group",
    "También se ha borrado lo que se quedaba sin barra: {}": "What was left without a bar has been deleted too: {}",
    "No se han puesto las cotas. {}": "The dimensions were not added. {}",
    "Cotas puestas: {}": "Dimensions added: {}",
    "No falta ninguna cota": "No dimension is missing",
    "TikZ suelto: compila en cualquier sitio.\nCon macros: más corto, y necesita {}, que se copia al lado.":
        "Loose TikZ: compiles anywhere.\nWith macros: shorter, and it needs {}, which is copied next to it.",
    "Ya hay un {} distinto": "There is already a different {}",
    "TikZ suelto": "Loose TikZ",
    "Con macros": "With macros",
    "Cambiarlo por el de Sextant": "Replace it with Sextant's",
    # --- structure_sheet.py y su tecla h ---
    "Viga del editor de estructuras": "Beam from the structure editor",
    "a la Hoja solo va una viga recta y horizontal": "only a straight, horizontal beam goes to the Sheet",
    "{}: está separada de la otra barra; {}": "{}: it is apart from the other bar; {}",
    "la viga no tiene apoyos": "the beam has no supports",
    "la viga no tiene cargas": "the beam has no loads",
    "{}: está girado, y a la Hoja solo van los apoyos móviles que sujetan en vertical":
        "{}: it is turned, and only rollers that hold vertically go to the Sheet",
    "{}: a la Hoja solo va un empotramiento en un extremo de la viga":
        "{}: only a fixed support at one end of the beam goes to the Sheet",
    "{}: está justo en una rótula. Ponlo un poco a un lado, para que se sepa cuál de los dos trozos lo lleva":
        "{}: it is right at a hinge. Move it slightly to one side, to tell which of the two parts carries it",
    "{}: falta su valor, o una letra": "{}: its value, or a letter, is missing",
    "{}: el número va seguido, sin espacios: {}{}": "{}: write the number without spaces: {}{}",
    "{}: la letra {} ya tiene otro valor en el dibujo": "{}: the letter {} already has another value in the drawing",
    "La letra {} depende de sí misma": "The letter {} depends on itself",
    "{}: su valor lleva una unidad como [{}]": "{}: its value needs a unit like [{}]",
    "No se sabe cuánto mide la viga: falta una cota, o la escala del dibujo":
        "The length of the beam is unknown: a dimension, or the scale of the drawing, is missing",
    "No se sabe a qué distancia del extremo izquierdo está {}: falta una cota, o la escala del dibujo":
        "The distance from the left end to {} is unknown: a dimension, or the scale of the drawing, is missing",
    "{}: no cuadra con las demás cotas": "{}: it does not match the other dimensions",
    "Las cotas no cuadran con el dibujo: con ellas, las cosas quedan en otro orden":
        "The dimensions do not match the drawing: with them, things end up in another order",
    "Las letras de los apoyos van por orden: {}": "The supports are lettered in order: {}",
    "{} es {} en el dibujo": "{} is {} in the drawing",
    "Con signo menos, lo que va hacia arriba o en sentido antihorario":
        "With a minus sign, whatever points up or turns anticlockwise",
    "Falta dar valor a estas letras: borra las dos barras y escribe su número":
        "These letters still need a value: delete the two slashes and type the number",
    "✓ Enviada a la Hoja. Allí falta dar valor a: {}": "✓ Sent to the Sheet. There, these still need a value: {}",
    "✓ Enviada a la Hoja, ya resuelta. Esc vuelve a ella": "✓ Sent to the Sheet, already solved. Esc goes back to it",

    # --- cycles.py, cycle_*.py: ciclos termodinámicos ---
    "Archivo .sx de una hoja o .sxt de un ciclo.": "An .sx file of a sheet or an .sxt file of a cycle.",
    "w_neto": "w_net",
    "W_neto": "W_net",
    "q_ent": "q_in",
    "Ciclo": "Cycle",
    "Estado {}": "State {}",
    "Datos": "Data",
    "Valores iniciales": "Initial values",
    "está dañado o no es un ciclo de Sextant": "it is damaged or is not a Sextant cycle",
    "equipo": "device",
    "gas ideal": "ideal gas",
    "gas con cp constante": "gas with constant cp",
    "enfriador": "cooler",
    "Gas": "Gas",
    "Un gas con cp constante necesita los dos datos: cp y gamma": "A gas with constant cp needs both data: cp and gamma",
    "{}: una bomba no mueve un gas: pon un compresor": "{}: a pump does not move a gas: use a compressor",
    "γ tiene que ser mayor que 1: {}": "γ must be greater than 1: {}",
    "cp tiene que ser mayor que 0: {}": "cp must be greater than 0: {}",
    "fluido real": "real fluid",
    "EER (frío)": "EER (cooling)",
    "COP (calor)": "COP (heating)",
    "Σq − Σw − Δh": "Σq − Σw − Δh",
    "Buscado: {}": "Searched: {}",
    "Solución {} de {}": "Solution {} of {}",
    "P, igual en las tuberías {}": "P, the same in pipes {}",
    "No se ha encontrado ninguna solución con estos datos. Comprueba que son posibles o da una presión, una temperatura o un rendimiento en lugar de un resultado":
        "No solution has been found with these data. Check that they are possible, or give a pressure, a temperature or an efficiency instead of a result",
    "Falta 1 dato. Con cualquiera de estos basta:": "1 datum is missing. Any of these is enough:",
    "Faltan {} datos. Elige entre estos:": "{} data are missing. Choose from these:",
    "Sobra 1 dato. Quita uno de estos:": "There is 1 datum too many. Remove one of these:",
    "Sobran {} datos. Quita de entre estos:": "There are {} data too many. Remove some of these:",
    "{}: la presión sube, y una válvula solo la baja": "{}: the pressure rises, and a valve only lowers it",
    "{}: le entra vapor (x = {:.3g}), y una bomba solo mueve líquido":
        "{}: vapor goes into it (x = {:.3g}), and a pump only moves liquid",
    "Con estos datos hay que buscar dos incógnitas a la vez, y Sextant solo busca una: cambia un resultado (η, x, W...) por una presión, una temperatura o un rendimiento":
        "These data need a search for two unknowns at once, and Sextant only searches for one: replace a result (η, x, W...) with a pressure, a temperature or an efficiency",
    "la potencia neta": "the net power",
    "el rendimiento del ciclo": "the efficiency of the cycle",
    "{}: la entropía baja {:.3g} kJ/kg·K sin ceder calor: con estos datos es imposible":
        "{}: the entropy falls by {:.3g} kJ/kg·K without giving off heat: impossible with these data",
    "{}: da trabajo en lugar de consumirlo": "{}: gives work instead of using it",
    "{}: cede calor en lugar de tomarlo": "{}: gives off heat instead of taking it",
    "{}: consume trabajo en lugar de darlo": "{}: uses work instead of giving it",
    "{}: toma calor en lugar de cederlo": "{}: takes heat instead of giving it off",
    "tubería {} ({} → {})": "pipe {} ({} → {})",
    "turbina": "turbine",
    "compresor": "compressor",
    "bomba": "pump",
    "caldera": "boiler",
    "condensador de vapor": "condenser",
    "recalentador": "reheater",
    "evaporador": "evaporator",
    "válvula": "valve",
    "«{}» no se entiende: escribe un número y su unidad, como 80 [bar]":
        "\"{}\" is not understood: type a number and its unit, such as 80 [bar]",
    "{} va de 0 a 1 (o en %): {}": "{} goes from 0 to 1 (or in %): {}",
    "fuera": "outside",
    "El ciclo no tiene ningún equipo": "The cycle has no devices",
    "«{}» no es el nombre de un fluido": "\"{}\" is not the name of a fluid",
    "Hay dos circuitos separados: cada ciclo va en su archivo":
        "There are two separate loops: each cycle goes in its own file",
    "ciclo": "cycle",
    "«{}» no es una unidad de {}": "\"{}\" is not a unit of {}",
    "«{}»: {} no lleva unidad": "\"{}\": {} has no unit",
    "Este Sextant no conoce el equipo «{}»": "This Sextant does not know the device \"{}\"",
    "El nombre de un equipo solo lleva letras, números y _: «{}»":
        "The name of a device only has letters, numbers and _: \"{}\"",
    "Un equipo no se puede llamar «{}»: es el nombre de un resultado":
        "A device cannot be called \"{}\": it is the name of a result",
    "Hay dos equipos que se llaman «{}»": "There are two devices called \"{}\"",
    "{}: tiene que tener una tubería de entrada y una de salida, y tiene {} y {}":
        "{}: it must have one inlet pipe and one outlet pipe, and it has {} and {}",
    "Hay una tubería que no está unida a ningún equipo": "There is a pipe that is not joined to any device",
    "Hay dos tuberías con el número {}": "There are two pipes with the number {}",
    "{}: un gas ideal no tiene título x": "{}: an ideal gas has no quality x",
    "Una tubería va a «{}», que no es ningún equipo": "A pipe goes to \"{}\", which is not a device",
    "{}: no lleva el dato {}": "{}: it does not take the datum {}",
}
