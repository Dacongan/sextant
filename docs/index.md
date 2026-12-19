# Sextant

<img src="capturas/termo.svg" alt="Pestaña Termo de Sextant: campana del agua en el diagrama T-s, tres estados marcados y la tabla de propiedades" width="100%">

Sextant está pensado para clase: cálculos pesados y consultas rápidas sin salir de la terminal. Por ejemplo, operar con impedancias, resolver un sistema o sacar la entalpía del vapor a 10 bar y 300 °C, o el agua que condensa en una batería de frío. Las cuentas las hacen librerías probadas (SymPy, NumPy, CoolProp, Pint). Sextant pone la interfaz, los atajos y el formato de salida, que es como el de los libros.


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
| **Cómo** | `sextant` | `sextant calc "…"`, `solve`, `plot`, `thermo`, `table`, `psychro` |
| **Para qué** | sesiones de trabajo: historial, variables, diagramas | una respuesta al momento, o copiarla en un informe |
| **Arranque** | la interfaz sale al instante; SymPy y CoolProp se cargan detrás | `sextant calc "2+2"` responde en menos de 1 s |

`sx` es un alias corto de `sextant`, y los subcomandos tienen alias en español: `resolver`, `termo`, `tabla` y `psicro`.

```console
sextant                              # abre la interfaz en la pestaña Hoja
sextant ciclo.sx                     # abre esa hoja (o: sextant hoja ciclo.sx)
sextant solve ciclo.sx               # resuelve la hoja como sistema, sin abrir la interfaz
sextant thermo                       # abre la interfaz en la pestaña Termo
sextant psychro                      # abre la interfaz en la pestaña Psicro
sextant plot "x*y, (x,-1,1), (y,-1,1)" # abre una gráfica en el visor
sextant --help                       # ayuda; cada comando trae ejemplos (sextant thermo --help)
```
