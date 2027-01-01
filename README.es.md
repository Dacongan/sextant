<h1 align="center">Sextant</h1>

<p align="center">
  <b>Resolvedor de ecuaciones para la terminal, con unidades, termodinámica, vigas y circuitos, que exporta a LaTeX</b>
</p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-33ff66?style=flat-square&labelColor=000000">
  <img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-33ff66?style=flat-square&labelColor=000000">
  <img alt="Versión 1.5.0" src="https://img.shields.io/badge/versi%C3%B3n-1.5.0-ffb000?style=flat-square&labelColor=000000">
  <a href="https://github.com/Dacongan/sextant/actions/workflows/tests.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/Dacongan/sextant/tests.yml?branch=main&label=tests&style=flat-square&labelColor=000000"></a>
  <a href="https://dacongan.github.io/sextant/"><img alt="Documentación" src="https://img.shields.io/badge/docs-dacongan.github.io-5f6f5f?style=flat-square&labelColor=000000"></a>
  <a href="https://doi.org/10.5281/zenodo.25615117"><img alt="DOI 10.5281/zenodo.25615117" src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25615117-5f6f5f?style=flat-square&labelColor=000000"></a>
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
| Propagación de incertidumbres | Sí (`230 ± 2 [V]`) | Sí |
| Optimización | No | Sí |
| Arrays y bucles `Duplicate` | Parcial (matrices, sin `Duplicate`) | Sí |
| Ventana de diagramas (esquema con datos y resultados) | Parcial (solo circuitos) | Sí |
| Gratis | Sí | No |
| Código abierto | Sí (MIT) | No |
| Nativo en macOS y Linux | Sí | No |
| Archivos de texto plano que funcionan con git | Sí (`.sx`, UTF-8) | No |
| Funciona en una terminal (también por SSH) | Sí | No |
| Exportación vectorial de gráficas para LaTeX (PDF, SVG) | Sí | Parcial |

## Primeros pasos

Necesitas **Python 3.11 o posterior** y [pipx](https://pipx.pypa.io). No hace falta compilar nada: todas las dependencias, también CoolProp, se instalan ya compiladas. El paquete se llama `sextant-eng` porque el `sextant` de PyPI es otro programa; el comando sigue siendo `sextant`. Los tests se ejecutan en Linux, macOS y Windows.

```console
pipx install sextant-eng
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
| `sextant latex ciclo.sx` | exporta una hoja a LaTeX: fórmulas, resultados y gráficas |
| `sextant informe hojas/` | los valores, las tablas y las gráficas de tus hojas, para citarlos en LaTeX con `\sx{P}` |
| `sextant thermo`, `sextant psychro` | abren la pantalla de Termodinámica o de Psicrometría |
| `sextant circuits` | editor de circuitos: se dibujan con el ratón o el teclado, se resuelven (en continua y en alterna) y se llevan a LaTeX como código `circuitikz` |
| `sextant structures` | editor de estructuras: vigas, pórticos y arcos con sus cargas y sus cotas, que salen en TikZ y en PDF |
| `sextant materials` | catálogo de materiales: aleaciones, compuestos, cerámicas, maderas y polímeros, con filtros, su fuente, diagramas de Ashby y curva de tensión-deformación |
| `sextant materials 7075-T6` | los datos de un material |
| `sextant elements` | tabla periódica, normal o ampliada |
| `sextant naval` | pantalla de ingeniería naval: casco en 3D sombreado con K, B, G y M, hidrostáticas y estabilidad |
| `sextant units "250 MPa" ksi` | cambia de unidad |
| `sextant --help` | ayuda; cada comando trae ejemplos (`sextant thermo --help`) |

En la interfaz, **Ctrl+R** resuelve la hoja, **Ctrl+F** abre el menú de funciones (cada una con su formulario y la vista previa del resultado), **Ctrl+G** abre la gráfica de la línea del cursor, **Ctrl+L** exporta la hoja a LaTeX y **Ctrl+S** guarda.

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
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/viga.svg" alt="Diagramas de una viga de 8 metros empotrada a la izquierda y apoyada a la derecha: el cortante, el flector con lo positivo hacia abajo y la deformada, con el valor escrito en cada punto importante"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/mohr.svg" alt="Círculo de Mohr de un punto con sus tensiones principales y su tensión tangencial máxima; al lado, el cuadradito con las tensiones dadas y el mismo girado 15,48 grados, con las principales"></td>
  </tr>
  <tr>
    <td><b>Vigas.</b> Isostáticas e hiperestáticas, con rótulas: reacciones, diagramas, tensiones, giros y flecha, con sus pasos. La sección, de piezas o de tus perfiles, con su tabla de Steiner.</td>
    <td><b>Tensiones y pandeo.</b> El círculo de Mohr, Von Mises y Tresca en un punto, el peor punto de una viga y el pandeo con Euler, Johnson-Ostenfeld y el Eurocódigo 3.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/estructuras.svg" alt="Editor de estructuras: un pórtico a dos aguas con una rótula, viento en un pilar, una carga en el faldón, un peso y sus cotas; a la derecha, la paleta de elementos y las propiedades de la carga elegida"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/estructuras-pdf.svg" alt="El mismo pórtico en el PDF, con sus apoyos, cargas y cotas, los ejes de cada barra y una leyenda con el criterio de signos"></td>
  </tr>
  <tr>
    <td><b>Editor de estructuras.</b> Vigas, pórticos y arcos, con el ratón o con el teclado (<code>sextant structures</code>). Una viga recta pasa a la Hoja con una tecla, y allí se resuelve.</td>
    <td><b>En LaTeX.</b> El dibujo sale en TikZ, con las cotas y los textos colocados sin pisarse y el criterio de signos en una leyenda. No calcula pórticos ni arcos: los dibuja.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/circuitos.svg" alt="Editor de circuitos: una fuente de tensión, una de corriente y tres resistencias, una de ellas girada 30 grados, con sus nombres, valores y polaridades; a la derecha, la paleta de elementos y las propiedades del elegido"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/circuitos-resultados.svg" alt="Resultados del mismo circuito: a la izquierda, la tensión de cada elemento sobre el dibujo; a la derecha, las tensiones de los nudos y la tensión, la corriente y la potencia de cada elemento"></td>
  </tr>
  <tr>
    <td><b>Editor de circuitos.</b> 60 elementos, con el ratón o con el teclado. Sale en código circuitikz, listo para LaTeX (<code>sextant circuits</code>).</td>
    <td><b>Resultados.</b> Ctrl+R lo resuelve en continua o en alterna, con los pasos, el balance de potencias y los equivalentes de Thévenin y Norton. De ahí, a la Hoja o a LaTeX.</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/informe.svg" alt="Primera página del informe de ejemplo: la ley de Ohm con una bobina, con una tabla de lecturas, cada una con su incertidumbre, la ecuación del ajuste y la resistencia, 10,0 ± 0,1 ohmios. Los datos son inventados"></td>
    <td><img src="https://raw.githubusercontent.com/Dacongan/sextant/main/docs/capturas/informe-grafica.svg" alt="La figura del mismo informe: tensión y corriente con sus barras de error y la recta del ajuste"></td>
  </tr>
  <tr>
    <td><b>Informes en LaTeX.</b> Los números, las tablas y las gráficas salen de tu hoja: escribes <code>\sx{R}</code> y aparece el valor con su ± y su unidad. Este es el <a href="https://github.com/Dacongan/sextant/tree/main/examples/informe">informe de ejemplo</a>, con datos inventados.</td>
    <td><b>Si cambian los datos</b>, <code>sextant informe hojas/</code> los exporta otra vez y el documento cambia solo. Un nombre que no existe da un error al compilar, nunca un hueco.</td>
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

Más hojas en [`examples/`](https://github.com/Dacongan/sextant/tree/main/examples): el mismo ciclo con una tabla paramétrica de la presión de la caldera ([`rankine_presion.sx`](https://github.com/Dacongan/sextant/blob/main/examples/rankine_presion.sx)), un ciclo Brayton de aire como gas ideal ([`brayton.sx`](https://github.com/Dacongan/sextant/blob/main/examples/brayton.sx)), una climatización con su diagrama psicrométrico ([`climatizacion.sx`](https://github.com/Dacongan/sextant/blob/main/examples/climatizacion.sx)), un circuito en alterna con fasores en Ω, A y kVA ([`fasores.sx`](https://github.com/Dacongan/sextant/blob/main/examples/fasores.sx)), las hidrostáticas de una gabarra desde su cartilla de semimangas ([`hidrostatica.sx`](https://github.com/Dacongan/sextant/blob/main/examples/hidrostatica.sx)), la curva GZ de un buque a grandes ángulos ([`estabilidad.sx`](https://github.com/Dacongan/sextant/blob/main/examples/estabilidad.sx)), las tensiones de una viga armada, con su sección ([`viga_armada.sx`](https://github.com/Dacongan/sextant/blob/main/examples/viga_armada.sx)), una viga hiperestática con sus diagramas ([`vigas.sx`](https://github.com/Dacongan/sextant/blob/main/examples/vigas.sx)), el círculo de Mohr y el pandeo de un puntal ([`tensiones.sx`](https://github.com/Dacongan/sextant/blob/main/examples/tensiones.sx)), el ensayo de una bomba con la incertidumbre de cada medida ([`ensayo_bomba.sx`](https://github.com/Dacongan/sextant/blob/main/examples/ensayo_bomba.sx)) y la ley de Ohm con datos inventados, con su tabla, sus barras de error y su recta ([`ley_de_ohm.sx`](https://github.com/Dacongan/sextant/blob/main/examples/ley_de_ohm.sx)). También hay circuitos: dos mallas en continua ([`dos_mallas.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/dos_mallas.sxc)), uno en alterna ([`fasores.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/fasores.sxc)), una carga trifásica desequilibrada ([`trifasica.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/trifasica.sxc)) y un equivalente de Thévenin ([`thevenin.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/thevenin.sxc)). Los tests abren cada archivo.

## Comprobado frente al NIST

Los tests comparan los resultados con el [NIST Chemistry WebBook](https://webbook.nist.gov/chemistry/fluid/), que es público. Cada valor sale de la consulta enlazada en su fila (24 de diciembre de 2026):

| Propiedad | Estado | NIST | Sextant | Error relativo | URL |
|---|---|---|---|---|---|
| Agua: h | 10 bar, 300 °C | 3051.6324 kJ/kg | 3051.6324 kJ/kg | < 0.00001 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=10&TLow=200&THigh=300&TInc=100&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Agua: T de saturación | 10 bar | 179.87801 °C | 179.87801 °C | < 0.00001 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatT&Digits=8&PLow=10&PHigh=10&PInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Agua: P de saturación | 100 °C | 101.41800 kPa | 101.41800 kPa | < 0.00001 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatP&Digits=8&TLow=100&THigh=100&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Agua: h | 50 bar, 20 °C | 88.606939 kJ/kg | 88.606939 kJ/kg | < 0.00001 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=50&TLow=20&THigh=20&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| R134a: h del vapor saturado | −10 °C, referencia ASHRAE | 244.52054 kJ/kg | 244.52087 kJ/kg | 0.00013 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C811972&Type=SatP&Digits=8&TLow=-10&THigh=-10&TInc=1&RefState=ASH&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| N₂, gas ideal: h | 300 K, 100 Pa | 311.41709 kJ/kg | 311.41731 kJ/kg | 0.00007 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7727379&Type=IsoBar&Digits=8&P=0.001&TLow=26.85&THigh=726.85&TInc=700&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| N₂, gas ideal: h | 1000 K, 100 Pa | 1075.6541 kJ/kg | 1075.6541 kJ/kg | < 0.00001 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7727379&Type=IsoBar&Digits=8&P=0.001&TLow=26.85&THigh=726.85&TInc=700&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |

- Las coincidencias casi exactas son las esperadas: CoolProp y el NIST usan las mismas formulaciones de referencia (IAPWS-95 para el agua), así que la tabla comprueba que Sextant usa bien CoolProp (unidades, referencias, entradas), no la física.
- El NIST WebBook no incluye el aire ni el aire húmedo. El gas ideal se comprueba con N₂, comparando `gas_ideal` con el gas real del NIST a 100 Pa, donde los dos coinciden; el aire usa el modelo de CoolProp.
- La psicrometría se comprueba con balances de masa y energía en los tests.
- En los refrigerantes, la entalpía depende del estado de referencia: al NIST se le pide el mismo que usa Sextant, ASHRAE.

## Documentación

La referencia completa está en **[dacongan.github.io/sextant](https://dacongan.github.io/sextant/)**: todas las funciones por categorías, termodinámica, psicrometría, unidades, el teclado y cómo está organizado el código.

- [Cómo contribuir](https://github.com/Dacongan/sextant/blob/main/CONTRIBUTING.es.md): cómo añadir un módulo.
- **Cómo citarlo:** usa el DOI [10.5281/zenodo.25615117](https://doi.org/10.5281/zenodo.25615117), que lleva siempre a la última versión, o [`CITATION.cff`](https://github.com/Dacongan/sextant/blob/main/CITATION.cff) (GitHub lo muestra como «Cite this repository»).
- **Licencia:** [MIT](https://github.com/Dacongan/sextant/blob/main/LICENSE). Hecho por David Conesa Pagán ([@Dacongan](https://github.com/Dacongan)). Propiedades termodinámicas con [CoolProp](http://www.coolprop.org) (Bell et al., 2014, *Ind. Eng. Chem. Res.* 53(6), 2498–2508).
