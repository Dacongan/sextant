<h1 align="center">Sextant</h1>

<p align="center">
  <b>Calculadora de ingeniería para la terminal.</b><br>
  Sistemas de ecuaciones, termodinámica, psicrometría, fasores y métodos numéricos, con unidades,<br>
  en una interfaz de texto o en una sola línea de comandos.
</p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-33ff66?style=flat-square&labelColor=000000">
  <img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-33ff66?style=flat-square&labelColor=000000">
  <img alt="Versión 0.17.0" src="https://img.shields.io/badge/versi%C3%B3n-0.17.0-ffb000?style=flat-square&labelColor=000000">
  <a href="https://github.com/Dacongan/sextant/actions/workflows/tests.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/Dacongan/sextant/tests.yml?branch=main&label=tests&style=flat-square&labelColor=000000"></a>
  <a href="https://dacongan.github.io/sextant/"><img alt="Documentación" src="https://img.shields.io/badge/docs-dacongan.github.io-5f6f5f?style=flat-square&labelColor=000000"></a>
</p>

<p align="center"><a href="https://github.com/Dacongan/sextant/blob/main/README.md">Read in English</a></p>

<p align="center">
  <img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/demo.gif" alt="Demo: un ciclo Rankine ideal escrito en cualquier orden en la Hoja, resuelto con Ctrl+R; después su diagrama T-s se abre en el visor y se exporta a ts.pdf" width="100%">
</p>

Sextant es una calculadora para el trabajo de ingeniería en la terminal: consultas rápidas (la entalpía del vapor a 10 bar y 300 °C, el agua que condensa en una batería de frío) y cálculos más pesados (un sistema de ecuaciones con propiedades termodinámicas dentro). Las cuentas las hacen librerías probadas (SymPy, NumPy/SciPy, CoolProp, Pint); Sextant pone la interfaz, los atajos y una salida como la de los libros.

## Por qué Sextant

La Hoja de Sextant funciona como la ventana de ecuaciones de [EES](https://fchartsoftware.com/ees/): escribes ecuaciones con unidades en cualquier orden y las resuelve como un sistema. La tabla recoge lo que tiene cada programa y lo que le falta.

| | Sextant | EES |
|---|:---:|:---:|
| Ecuaciones en cualquier orden, resueltas por bloques | Sí | Sí |
| Comprobación de unidades en cada ecuación | Sí | Sí |
| Propiedades de fluidos reales (vapor, refrigerantes) | Sí (CoolProp, 240 fluidos) | Sí |
| Funciones de propiedades además de fluidos reales y aire húmedo (gas ideal, incompresibles, sólidos) | Parcial (gas ideal) | Sí |
| Propiedades y procesos del aire húmedo | Sí | Sí |
| Incógnitas complejas (circuitos en alterna) | Sí | Sí |
| Tablas paramétricas | Sí (de un dato, `barrido`) | Sí |
| Optimización | No | Sí |
| Propagación de incertidumbres | No | Sí |
| Arrays y bucles `Duplicate` | Parcial (matrices, sin `Duplicate`) | Sí |
| Ventana de diagramas (esquema con datos y resultados) | No | Sí |
| Gratis | Sí | No |
| Código abierto | Sí (MIT) | No |
| Nativo en macOS y Linux | Sí | No |
| Archivos de texto plano que funcionan con git | Sí (`.sx`, UTF-8) | No |
| Funciona en una terminal (también por SSH) | Sí | No |
| Exportación vectorial de gráficas para LaTeX (PDF, SVG) | Sí | Parcial |

## Primeros pasos

Necesitas **Python 3.11 o posterior** y [pipx](https://pipx.pypa.io). No hace falta compilar nada: todas las dependencias, también CoolProp, se instalan ya compiladas. Los tests se ejecutan en Linux, macOS y Windows.

```console
pipx install git+https://github.com/Dacongan/sextant
```

```console
$ sextant calc "(3+4j)*(2-1j)"
10 + 5j  =  11.180 ∠ 26.57°

$ sextant thermo agua P=10bar T=300C
Water · vapor sobrecalentado · referencia IAPWS
         valor  unidad
T          300  °C
P           10  bar
h       3051.6  kJ/kg
s       7.1246  kJ/kg·K
...
```

| Comando | Qué hace |
|---|---|
| `sextant` (o `sx`) | abre la interfaz en la Hoja; con `Ctrl+P`, las herramientas |
| `sextant ciclo.sx` | abre una hoja |
| `sextant solve ciclo.sx` | resuelve una hoja sin abrir la interfaz |
| `sextant thermo`, `sextant psychro` | abren la pantalla de Termodinámica o de Psicrometría |
| `sextant materials` | catálogo de materiales: aleaciones, compuestos, cerámicas, maderas y polímeros, con filtros, su fuente, diagramas de Ashby y curva de tensión-deformación |
| `sextant materials 7075-T6` | los datos de un material |
| `sextant elements` | tabla periódica, normal o ampliada |
| `sextant naval` | pantalla de ingeniería naval: casco en 3D sombreado con K, B, G y M, hidrostáticas y estabilidad |
| `sextant units "250 MPa" ksi` | cambia de unidad |
| `sextant --help` | ayuda; cada comando trae ejemplos (`sextant thermo --help`) |

En la interfaz, **Ctrl+R** resuelve la hoja, **Ctrl+F** abre el menú de funciones (cada una con su formulario y la vista previa del resultado), **Ctrl+G** abre la gráfica de la línea del cursor y **Ctrl+S** guarda.

Sextant funciona en **español y en inglés**. Sigue el idioma de tu sistema; para cambiarlo, usa `Ctrl+P` → *Idioma* o `sextant --lang es`. Las funciones tienen un nombre en cada idioma (`estado` y `state`) y los dos valen siempre, así que las hojas se pueden compartir.

## Galería

<table>
  <tr>
    <td width="50%"><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/hoja.svg" alt="La Hoja: las líneas de una turbina de vapor y de un circuito de alterna, el resultado de cada línea a la derecha y la tabla completa de la línea del cursor debajo"></td>
    <td width="50%"><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/sistemas.svg" alt="Hoja resuelta con Ctrl+R: una turbina escrita en desorden y dos corrientes de malla complejas, con la tabla de la solución, los bloques y los residuos"></td>
  </tr>
  <tr>
    <td><b>Hoja.</b> Cada línea se calcula al escribir, con las unidades entre corchetes (<code>P1 = 10 [bar]</code>). Debajo, el resultado completo de la línea del cursor.</td>
    <td><b>Resolvedor.</b> Ctrl+R resuelve la hoja entera como un sistema, en cualquier orden y por bloques, con incógnitas complejas y propiedades dentro de las ecuaciones.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/termo.svg" alt="Termodinámica: campana del agua en el diagrama T-s, tres estados numerados y la tabla de propiedades"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/psicro.svg" alt="Psicrometría: diagrama psicrométrico con curvas de humedad relativa y entalpía, cuatro estados unidos por procesos y el balance del último proceso"></td>
  </tr>
  <tr>
    <td><b>Termodinámica.</b> Dos propiedades cualesquiera de cualquier fluido de CoolProp, el estado en los diagramas T-s, p-h, P-v o h-s y tablas de saturación en columnas f, g y fg.</td>
    <td><b>Psicrometría.</b> Estados y procesos del aire húmedo en el diagrama psicrométrico, con el calor sensible, latente y total por kg de aire seco.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/materiales.svg" alt="Catálogo de materiales con el aluminio 7075 elegido: lista por familias, ficha con su fuente, diagrama de Ashby y curva de tensión-deformación"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/tabla-periodica.svg" alt="Tabla periódica con el hierro elegido, sus propiedades y su último orbital"></td>
  </tr>
  <tr>
    <td><b>Materiales.</b> Unas cien aleaciones aeronáuticas, 39 compuestos, 52 cerámicas, 194 maderas y 70 polímeros, cada dato con su fuente, con filtros (tracción, corrosión en agua de mar…), diagramas de Ashby, rankings y una curva de tensión-deformación aproximada.</td>
    <td><b>Tabla periódica.</b> Los 118 elementos, en 18 o 32 columnas, con sus propiedades y sus orbitales en 3D.</td>
  </tr>
</table>

## Ejemplo: un ciclo Rankine ideal

[`examples/rankine.sx`](https://github.com/Dacongan/sextant/blob/main/examples/rankine.sx) es la hoja de la demo. Las ecuaciones van antes que los datos, sin ningún orden; el texto entre comillas dobles es un comentario. `estado('Water', P=…, s=…)` es un estado del agua dado por dos propiedades, y `e3.h`, su entalpía.

```
"Ciclo Rankine ideal, escrito en cualquier orden: Ctrl+R lo resuelve"
eta = W_neto/Q_in [%]
W_neto = m*((e3.h - e4.h) - (e2.h - e1.h))
Q_in = m*(e3.h - e2.h) [MW]
e4 = estado('Water', P=P_baja, s=e3.s)
e2 = estado('Water', P=P_alta, s=e1.s)
e3 = estado('Water', P=P_alta, T=T_max)
e1 = estado('Water', P=P_baja, x=0)
"Datos"
W_neto = 50 [MW]
P_alta = 30 [bar]
T_max = 350 [C]
P_baja = 0.1 [bar]
"Resultados"
m [kg/s]
e4.x
diagrama(e1, e2, e3, e4)
```

`sextant solve examples/rankine.sx` da el rendimiento térmico, el calor aportado, el caudal de vapor y el título a la salida de la turbina (aquí se omite la lista de bloques):

```
Solución de examples/rankine.sx
variable  valor
η         33.443 %
Wneto     50 MW
Qin       149.51 MW
m         51.179 kg/s
e3        Water · vapor sobrecalentado · referencia IAPWS …
e4        Water · mezcla saturada · referencia IAPWS …
e2        Water · líquido comprimido · referencia IAPWS …
e1        Water · líquido saturado · referencia IAPWS …
Pbaja     0.1 bar
Palta     30 bar
Tmax      350 °C

Otras líneas:
   15  m [kg/s]  →  51.179 kg/s
   16  e4.x  →  0.81281
   17  diagrama(e1, e2, e3, e4)  →  ▸ gráfica 2D
...
11 incógnitas en 11 bloques · residuo máximo 1.4e-16 (línea 3)
```

Más hojas en [`examples/`](https://github.com/Dacongan/sextant/tree/main/examples): el mismo ciclo con una tabla paramétrica de la presión de la caldera ([`rankine_presion.sx`](https://github.com/Dacongan/sextant/blob/main/examples/rankine_presion.sx)), un ciclo Brayton de aire como gas ideal ([`brayton.sx`](https://github.com/Dacongan/sextant/blob/main/examples/brayton.sx)), una climatización con su diagrama psicrométrico ([`climatizacion.sx`](https://github.com/Dacongan/sextant/blob/main/examples/climatizacion.sx)), un circuito en alterna con fasores en Ω, A y kVA ([`fasores.sx`](https://github.com/Dacongan/sextant/blob/main/examples/fasores.sx)) y las hidrostáticas de una gabarra desde su cartilla de semimangas ([`hidrostatica.sx`](https://github.com/Dacongan/sextant/blob/main/examples/hidrostatica.sx)). Los tests abren cada una de ellas.

## Validación frente a Çengel

Los tests comparan los resultados con tablas y ejemplos resueltos de Çengel y Boles, *Termodinámica*. Algunos de ellos:

| Comprobación | Edición | Página | Sextant | Libro |
|---|---|---|---|---|
| Agua a 1 MPa y 300 °C: h (tabla A-6) |  |  | 3051.6 kJ/kg | 3051.6 kJ/kg |
| Agua saturada a 10 bar: T (A-5) |  |  | 179.88 °C | 179.88 °C |
| Agua saturada a 100 °C: P (A-4) |  |  | 101.42 kPa | 101.42 kPa |
| Agua a 5 MPa y 20 °C: h (A-7) |  |  | 88.61 kJ/kg | 88.61 kJ/kg |
| R134a saturado a −10 °C: hg (A-11) |  |  | 244.52 kJ/kg | 244.51 kJ/kg |
| Batería de frío, ej. 14-8: agua condensada |  |  | 0.131 kg/min | 0.131 kg/min |
| Batería de frío, ej. 14-8: calor retirado |  |  | 512 kJ/min | 511 kJ/min |
| Mezcla de corrientes, ej. 14-10: T y HR |  |  | 18.9 °C, 89 % | 19.0 °C, 89 % |

Las pequeñas diferencias en psicrometría vienen de que Çengel trata el aire como gas ideal y CoolProp usa un modelo de gas real.

## Documentación

La referencia completa está en **[dacongan.github.io/sextant](https://dacongan.github.io/sextant/)**: todas las funciones por categorías, termodinámica, psicrometría, unidades, el teclado y cómo está organizado el código.

- [Cómo contribuir](https://github.com/Dacongan/sextant/blob/main/CONTRIBUTING.es.md): cómo añadir un módulo.
- **Cómo citarlo:** con la v1.0 llegará un `CITATION.cff` con el DOI de Zenodo. Hasta entonces, cita la URL del repositorio.
- **Licencia:** [MIT](https://github.com/Dacongan/sextant/blob/main/LICENSE). Hecho por David Conesa Pagán ([@Dacongan](https://github.com/Dacongan)). Propiedades termodinámicas con [CoolProp](http://www.coolprop.org) (Bell et al., 2014, *Ind. Eng. Chem. Res.* 53(6), 2498–2508).
