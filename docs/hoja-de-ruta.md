# Hoja de ruta

- [x] **v0.1** Caja de cálculo, complejos y fasores, sistemas de ecuaciones, interfaz con pestañas.
- [x] **v0.2** Termodinámica: 240 fluidos, diagramas T-s, p-h, P-v y h-s y tablas tipo Çengel.
- [x] **v0.3** Psicrometría: estados, procesos y diagrama psicrométrico.
- [x] **v0.4** Cálculo (primitivas, integrales impropias, límites) y EDOs: `dsolve` y Euler, Euler mejorado, RK2 y RK4 con su tabla de pasos; gráficas 2D y 3D exportables a PDF.
- [x] **v0.4.1** Sistemas de EDOs con Euler explícito, implícito y RK4.
- [x] **v0.4.2** La Hoja: cálculo por líneas con unidades entre corchetes y archivos `.sx`, en lugar de la caja Calc.
- [x] **v0.4.3** Diagramas de Termo y Psicro exportables a PDF, SVG o PNG para LaTeX, desde la Hoja, las pestañas y la CLI.
- [x] **v0.5** Matrices con sintaxis de MATLAB (`[2 1 -1; -3 -1 2]`), Gauss-Jordan paso a paso, estadística (normal, t, χ², F, intervalos y contrastes) y ajustes por mínimos cuadrados con su gráfica.
- [x] **v0.6** Arquitectura naval: trapecios y Simpson con datos tabulados e hidrostática (flotación, carena, KB, BM, KM y TPC).
- [x] **v0.7** Sistemas de ecuaciones en la Hoja con `Ctrl+R`, en cualquier orden y por bloques, como en EES: valores iniciales, límites, unidades comprobadas, incógnitas complejas y termo dentro de las ecuaciones; `sextant solve hoja.sx`.
- [x] **v0.7.1** Electricidad: `[VAr]`, `[F]` como faradio, unidades eléctricas simplificadas (`V/Ω` → A) y `conj`, `re`, `im`.
- [x] **v0.8** Interfaz: tres pestañas (Hoja, Termo y Psicro), menú de funciones con `Ctrl+F`, autocompletado con `Tab` y versión del formato en los `.sx`.
- [x] **v0.9** Calidad y documentación: tests en Linux, macOS y Windows, fasores con unidades, README en inglés, hojas de ejemplo y validación.
- [x] **v0.10** Ingeniería naval en 3D (`sextant naval`), tablas paramétricas en la Hoja (`barrido`), matrices con unidades y más unidades de ingeniería.
- [x] **v0.11** Materiales (metales del MIL-HDBK-5J, índices y diagramas de Ashby) y tabla periódica con orbitales.
- [x] **v0.12** Compuestos y cerámicas, catálogo de materiales con filtros (tracción, corrosión…) y curva de tensión-deformación; teclas para Mac, buscador de funciones y errores explicados en español.
- [x] **v0.13** Todo en español y en inglés: interfaz, línea de comandos, nombres de función, datos y documentación.
- [x] **v0.14** Maderas y polímeros de altas prestaciones en el catálogo de materiales.
- [x] **v0.15** Interfaz sin pestañas: la Hoja a pantalla completa y las herramientas en `Ctrl+P`.
- [x] **v0.16** 56 plásticos comunes en el catálogo de materiales.
- [x] **v0.17** Gas ideal con cp variable, con aviso cuando el fluido real es líquido, y un ciclo Brayton de ejemplo.
- [x] **v1.0** Publicación en PyPI como `sextant-eng`, `CITATION.cff` y congelación de funciones.
- [x] **v1.0.1** La Hoja avisa antes de perder cambios y guarda una copia de recuperación.
- [x] **v1.1** Incertidumbres en la Hoja (`230 ± 2 [V]`), exportar una hoja a LaTeX y curva de estabilidad GZ a grandes ángulos.
- [x] **v1.2** Circuitos: editor con 60 elementos y código circuitikz, resolvedor en continua y en alterna con sus pasos, Thévenin y Norton, y hallar un valor. Un CSV con celdas vacías ya no mezcla filas.
- [x] **v1.3** Informes en LaTeX que toman sus números de la hoja (`\sx{P}`), columnas de datos con unidades e incertidumbre, ajustes con sus barras de error, trifásica con corrección del cos φ, transformada de Laplace directa e inversa y más distribuciones (binomial, Poisson, exponencial y ANOVA). Tema nuevo por defecto, neutro.
- [x] **v1.4** Resistencia de materiales: secciones (centroide, inercias, Steiner y perfiles), vigas isostáticas e hiperestáticas con sus diagramas y su flecha, y tensiones (círculo de Mohr, Von Mises, Tresca y pandeo).
- [x] **v1.5** Estructuras en 2D: un editor en el que dibujas vigas, pórticos y arcos con sus apoyos, cargas y cotas, y te da el dibujo en TikZ y en PDF, con el criterio de signos. Una viga recta pasa a la Hoja, que la resuelve.
- [ ] **v1.6** Ciclos termodinámicos: un editor en el que dibujas el esquema (caldera, turbina, condensador, bomba, compresor, válvula…), das los datos y te da los estados, los trabajos, los calores y el rendimiento, con sus pasos y en LaTeX.
- [ ] **v1.7** Fluidos: tuberías y pérdidas de carga, bombas y su punto de funcionamiento, y empujes sobre superficies.
- [ ] **v1.8** Estabilidad del buque: trimado, pesos, superficies libres y avería.

Los métodos numéricos que se estudian en clase (Euler, RK4, Simpson, Gauss-Jordan…) se programan a mano a propósito, para enseñar la tabla de pasos, y cada uno se compara con la librería de referencia indicando el error.

Lo que ha cambiado en cada versión está en el [CHANGELOG](https://github.com/Dacongan/sextant/blob/main/CHANGELOG.md). Desde la v1.0, cualquier cambio que rompa hojas `.sx` o nombres de atajos se anuncia en el CHANGELOG y sube la versión mayor. Si echas algo en falta, dilo en los [issues](https://github.com/Dacongan/sextant/issues).
