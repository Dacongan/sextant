---
hide:
  - navigation
---

<div class="sx-hero" markdown>

# Sextant

Calculadora de ingeniería para la terminal. Escribes las ecuaciones como en el papel, con sus unidades, y salen el resultado y los pasos.

[Primeros pasos](primeros-pasos.md){ .md-button .md-button--primary }
[Tutoriales](tutoriales.md){ .md-button }
[Chuleta](chuleta.md){ .md-button }

</div>

```console
pipx install sextant-eng
```

<img src="capturas/termo.svg" alt="Termodinámica en Sextant: campana del agua en el diagrama T-s, tres estados marcados y la tabla de propiedades" width="100%">

<div class="grid cards" markdown>

-   :material-console-line: **[La Hoja](hoja.md)**

    Cada línea se calcula al escribirla. `Ctrl+R` la resuelve entera como un sistema de ecuaciones.

-   :material-thermometer-lines: **[Termodinámica](termodinamica.md)**

    Estados, saturación, tablas y diagramas de 240 fluidos, y aire húmedo.

-   :material-sine-wave: **[Electricidad](electricidad.md)**

    Fasores, trifásica y un [editor de circuitos](circuitos.md) que los resuelve.

-   :material-bridge: **[Resistencia](resistencia.md)**

    Secciones, vigas, círculo de Mohr y pandeo, con sus pasos.

-   :material-function-variant: **[Matemáticas](calculo.md)**

    Integrales, ecuaciones diferenciales, matrices, Laplace y [estadística](estadistica.md).

-   :material-file-document-outline: **[LaTeX](informe.md)**

    Los números de tu hoja, dentro de tu informe y siempre al día.

</div>

Sextant es una calculadora para el trabajo de ingeniería en la terminal: consultas rápidas (la entalpía del vapor a 10 bar y 300 °C, el agua que condensa en una batería de frío, operar con impedancias) y cálculos más pesados (un sistema de ecuaciones con propiedades termodinámicas dentro). Las cuentas las hacen librerías probadas (SymPy, NumPy/SciPy, CoolProp, Pint). Sextant pone la interfaz, los atajos y el formato de salida, que es como el de los libros.

## En 30 segundos

```console
$ sextant calc "(3+4j)*(2-1j)"
10 + 5j  =  11.180 ∠ 26.57°

$ sextant calc "solve(x^2 - 2*x - 4, x)"
[1 - √5, 1 + √5]
≈ [-1.2361, 3.2361]

$ sextant table agua sobrecalentado 200 500 100 P=10
Water · Vapor sobrecalentado a 10 bar · referencia IAPWS
         T        v       u       h        s
        °C    m³/kg   kJ/kg   kJ/kg  kJ/kg·K
sat 179.88  0.19436  2582.7  2777.1    6.585
       200  0.20602  2622.2  2828.3   6.6955
       300  0.25799  2793.6  3051.6   7.1246
       400  0.30661  2957.9  3264.5   7.4669
       500  0.35411    3125  3479.1   7.7641

$ sextant psychro T=30 HR=50
Aire húmedo
T               30          °C
T húmeda        22.001      °C
T rocío         18.451      °C
HR              50          %
W               0.013373    kg/kg a.s.
...
```

Y `sextant`, sin nada más, abre la interfaz completa.

## Dos formas de usarlo

| | Interfaz (TUI) | Línea de comandos (CLI) |
|---|---|---|
| **Cómo** | `sextant` | `sextant calc "…"`, `solve`, `plot`, `thermo`, `table`, `psychro`, `units` |
| **Para qué** | sesiones de trabajo: historial, variables, diagramas | una respuesta al momento, o copiarla en un informe |
| **Arranque** | la interfaz sale al instante; SymPy y CoolProp se cargan detrás | `sextant calc "2+2"` responde en menos de 1 s |

`sx` es un alias corto de `sextant`, y los subcomandos tienen alias en español: `resolver`, `termo`, `tabla` y `psicro`.

```console
sextant                              # abre la interfaz en la Hoja
sextant ciclo.sx                     # abre esa hoja (o: sextant hoja ciclo.sx)
sextant solve ciclo.sx               # resuelve la hoja como sistema, sin abrir la interfaz
sextant latex ciclo.sx               # exporta la hoja a LaTeX (ciclo.tex)
sextant latex viga.sxe               # dibuja una estructura en LaTeX (viga.tex)
sextant informe hojas/               # sus valores, para citarlos en tu documento de LaTeX
sextant thermo                       # abre la interfaz en Termodinámica
sextant psychro                      # abre la interfaz en Psicrometría
sextant plot "x*y, (x,-1,1), (y,-1,1)" # abre una gráfica en el visor
sextant --help                       # ayuda; cada comando trae ejemplos (sextant thermo --help)
```

## Idioma

Sextant está en español y en inglés. Usa el español si tu sistema está en español y el inglés en los demás casos. Para cambiarlo:

| Para… | Haz esto |
|---|---|
| cambiarlo para siempre | `Ctrl+P` → *Idioma*; después cierra Sextant y ábrelo otra vez |
| cambiarlo solo una vez | `sextant --lang es` o `sextant --lang en` |
| fijarlo desde el entorno | la variable `SEXTANT_LANG`: `es` o `en` |

Las funciones de la Hoja tienen un nombre en cada idioma, como `estado` y `state`, y **los dos valen siempre**, esté Sextant en el idioma que esté. Una hoja escrita en un idioma se abre en el otro sin cambiar nada. Un nombre inglés solo es una función delante de un paréntesis, así que `air` o `state` también pueden ser variables.

## Hojas de ejemplo

En [`examples/`](https://github.com/Dacongan/sextant/tree/main/examples) hay hojas listas para abrir con `sextant <archivo>.sx`:

| Hoja | Qué calcula |
|---|---|
| [`rankine.sx`](https://github.com/Dacongan/sextant/blob/main/examples/rankine.sx) | ciclo Rankine ideal escrito en cualquier orden; `Ctrl+R` lo resuelve (o `sextant solve examples/rankine.sx`) |
| [`rankine_presion.sx`](https://github.com/Dacongan/sextant/blob/main/examples/rankine_presion.sx) | tabla paramétrica: rendimiento y título a la salida de la turbina según la presión de la caldera |
| [`brayton.sx`](https://github.com/Dacongan/sextant/blob/main/examples/brayton.sx) | ciclo Brayton de aire como gas ideal con cp variable, con rendimientos isentrópicos y diagrama T-s |
| [`ensayo_bomba.sx`](https://github.com/Dacongan/sextant/blob/main/examples/ensayo_bomba.sx) | ensayo de una bomba: rendimiento con la incertidumbre de cada medida |
| [`ley_de_ohm.sx`](https://github.com/Dacongan/sextant/blob/main/examples/ley_de_ohm.sx) | ley de Ohm con datos inventados: columnas con ±, tabla, recta y barras de error |
| [`climatizacion.sx`](https://github.com/Dacongan/sextant/blob/main/examples/climatizacion.sx) | mezcla de aire exterior y de retorno, batería de frío y recalentamiento, con su diagrama psicrométrico |
| [`fasores.sx`](https://github.com/Dacongan/sextant/blob/main/examples/fasores.sx) | circuito en alterna con impedancias en Ω, corrientes en A y potencias en kW, kVAr y kVA |
| [`hidrostatica.sx`](https://github.com/Dacongan/sextant/blob/main/examples/hidrostatica.sx) | hidrostáticas de una gabarra desde su cartilla de semimangas (volumen, Δ, KB, BM, KM, TPC) |
| [`estabilidad.sx`](https://github.com/Dacongan/sextant/blob/main/examples/estabilidad.sx) | curva GZ a grandes ángulos de un buque, con su gráfica, y qué pasa si el GM es negativo |
| [`viga_armada.sx`](https://github.com/Dacongan/sextant/blob/main/examples/viga_armada.sx) | sección de una viga de tres chapas y sus tensiones con M y V (datos inventados) |
| [`vigas.sx`](https://github.com/Dacongan/sextant/blob/main/examples/vigas.sx) | una viga hiperestática y la misma con una rótula: diagramas, tensiones y flecha (datos inventados) |
| [`tensiones.sx`](https://github.com/Dacongan/sextant/blob/main/examples/tensiones.sx) | el círculo de Mohr de un punto, el peor punto de una viga corta y el pandeo de un puntal (datos inventados) |

En [`examples/informe/`](https://github.com/Dacongan/sextant/tree/main/examples/informe) hay un informe de prácticas en LaTeX, con datos inventados, que toma sus números de una hoja ([cómo](informe.md)).

Y circuitos, que se abren igual y se resuelven con `Ctrl+R` ([cómo](circuitos.md#resolver)):

| Circuito | Qué es |
|---|---|
| [`dos_mallas.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/dos_mallas.sxc) | dos mallas en continua |
| [`fasores.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/fasores.sxc) | un circuito en alterna, a 50 Hz |
| [`trifasica.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/trifasica.sxc) | una carga trifásica desequilibrada en estrella, sin neutro |
| [`thevenin.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/thevenin.sxc) | una carga y el equivalente de Thévenin del resto |

Y estructuras, que se exportan a LaTeX con `sextant latex` ([cómo](estructuras.md)):

| Estructura | Qué es |
|---|---|
| [`viga.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/viga.sxe) | una viga con voladizo, una carga trapecial, una fuerza inclinada y un momento |
| [`portico.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/portico.sxe) | un pórtico a dos aguas con una rótula, viento y un peso |
| [`arco.sxe`](https://github.com/Dacongan/sextant/blob/main/examples/arco.sxe) | un arco parabólico de tres rótulas con media carga |

Las mismas hojas en inglés están en [`examples/en/`](https://github.com/Dacongan/sextant/tree/main/examples/en). Los tests abren cada una de ellas, así que siempre funcionan con la versión actual.
