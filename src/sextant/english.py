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
    '  sextant calc "(3+4j)*(2-1j)"    resultado directo\n\n'
    '  sx calc "solve(x^2-4, x)"       alias corto\n\n'
    "  sextant thermo agua P=10 T=300  estado del agua (alias: termo)\n\n"
    "  sextant psychro T=25 HR=50      aire húmedo (alias: psicro)\n\n"
    "  sextant naval                   casco en 3D, hidrostáticas y estabilidad\n\n"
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
        '  sextant calc "(3+4j)*(2-1j)"    direct result\n\n'
        '  sx calc "solve(x^2-4, x)"       short alias\n\n'
        "  sextant thermo water P=10 T=300 state of water\n\n"
        "  sextant psychro T=25 RH=50      moist air\n\n"
        "  sextant naval                   3D hull, hydrostatics and stability\n\n"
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
    "En el archivo, cada línea con «=» es una ecuación, en cualquier orden.\n"
    "T2 ~ 300 [C] da un valor inicial y 0 <= x2 <= 1 (o x2 >= 0) unos límites.":
        "Examples:\n\n"
        "  sextant solve cycle.sx      table with the solution, the blocks and the residuals\n\n"
        'In the file, each line with "=" is an equation, in any order.\n'
        "T2 ~ 300 [C] gives an initial value and 0 <= x2 <= 1 (or x2 >= 0) sets limits.",
    "Resuelve una hoja .sx como sistema de ecuaciones, sin abrir la interfaz.":
        "Solves an .sx sheet as a system of equations, without opening the interface.",
    "[red]Error:[/red] no se pudo abrir {}: {}": "[red]Error:[/red] could not open {}: {}",
    "[yellow]Aviso:[/yellow] {}": "[yellow]Warning:[/yellow] {}",
    "Solución de {}": "Solution of {}",
    "variable": "variable",
    "valor": "value",
    "\nOtras líneas:": "\nOther lines:",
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
    "Estado o saturación de un fluido. Sin argumentos abre la pestaña Termo.":
        "State or saturation of a fluid. Without arguments, opens the Thermo tab.",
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
    "Estado del aire húmedo. Sin argumentos abre la pestaña Psicro.":
        "State of moist air. Without arguments, opens the Psychro tab.",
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
    "Metales: L, LT o ST. Compuestos: 1 (fibra) o 2.":
        "Metals: L, LT or ST. Composites: 1 (fiber) or 2.",
    "Compuestos: temperatura del ensayo, en °C.": "Composites: test temperature, in °C.",
    "Compuestos: ensayos con humedad.": "Composites: tests with moisture.",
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
    "La función no tiene ningún dato llamado «{}»": 'The function has no argument called "{}"',
    "Ese resultado no tiene «{}»": 'That result has no "{}"',
    "Nombre desconocido: {}": "Unknown name: {}",
    "Nombre desconocido: {} (¿quieres decir {}?)": "Unknown name: {} (did you mean {}?)",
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
    "líneas no funcionen. Actualiza Sextant. Si la guardas, se guardará con el formato {}.":
        "This sheet uses format {} and this Sextant {} only reads up to {}: some lines may not "
        "work. Update Sextant. If you save it, it will be saved in format {}.",

    # --- solver.py ---
    "directa": "direct",
    "numérica": "numerical",
    "despejada": "solved",
    "solución numérica": "numerical solution",
    "adimensional": "dimensionless",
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
}
