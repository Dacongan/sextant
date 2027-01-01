# Termodinámica

Las propiedades se calculan con [CoolProp](http://www.coolprop.org), con ecuaciones de estado de referencia: **240 fluidos**.

| Grupo | Ejemplos |
|---|---|
| Agua (2) | agua (IAPWS-95, la formulación de referencia), agua pesada |
| Aire y gases (24) | aire, nitrógeno, oxígeno, argón, helio, hidrógeno, CO, CO₂, SF₆… |
| Refrigerantes naturales (6) | amoníaco (R717), CO₂ (R744), propano (R290), isobutano (R600a), butano, propileno |
| Refrigerantes HFO y HCFO (12) | R1234yf, R1234ze(E), R1233zd(E), R1336mzz(Z)… |
| Refrigerantes sin cloro, HFC y PFC (19) | R134a, R32, R125, R143a, R245fa… |
| Refrigerantes con cloro, CFC y HCFC (13) | R22, R12, R11, R123, R141b… |
| Mezclas con modelo propio (4) | R404A, R407C, R410A, R507A |
| Mezclas aproximadas (103) | R448A, R449A, R452A, R454B, R454C, R455A, R513A… |
| Hidrocarburos (32) | metano, etano, propano, butano, benceno, tolueno… |
| Siloxanos (8) | D4, D5, D6, MM, MDM… (ciclos ORC) |
| Otros fluidos (22) | etanol, metanol, acetona, éter dietílico… |

Los grupos de refrigerantes y de hidrocarburos salen de la fórmula química que da CoolProp. Algunos fluidos están en dos grupos: el CO₂ en gases y en refrigerantes naturales, y el propano en refrigerantes naturales y en hidrocarburos.

Los nombres se aceptan en mayúsculas o minúsculas, con o sin guion (`r134a`, `R-134a`), en español, con o sin tildes (`agua`, `amoníaco`, `nitrogeno`, `propano`) o por su número R (`R717`). `sextant thermo --lista` los muestra todos.

En la pantalla de Termodinámica y en el formulario de estado del menú de funciones (`Ctrl+F`), el botón **Catálogo** o `Ctrl+L` abre la lista por grupos. Se filtra al escribir, por el nombre de CoolProp, en español o por número R (`R744` encuentra el CO₂), y `Enter` pone la sustancia elegida en la casilla.

## Un estado: dos propiedades cualesquiera

```console
$ sextant thermo agua P=10bar T=300C
Water · vapor sobrecalentado · referencia IAPWS
         valor  unidad
T          300  °C
P           10  bar
h       3051.6  kJ/kg
s       7.1246  kJ/kg·K
v      0.25799  m³/kg
u       2793.6  kJ/kg
x            —
cp      2.1425  kJ/kg·K
cv      1.6096  kJ/kg·K
γ        1.331
ρ       3.8762  kg/m³
c       578.49  m/s
μ   2.0205e-05  Pa·s
k     0.045122  W/m·K
Pr     0.95939
```

- **Propiedades que se pueden dar:** `T P h s u v rho x`. CoolProp no admite los pares T-u, h-u ni s-u.
- **Fase:** sale en español: líquido comprimido, líquido saturado, mezcla saturada, vapor saturado, vapor sobrecalentado o fluido supercrítico.
- **Dentro de la campana:** cp, cv, la velocidad del sonido y las propiedades de transporte (μ, k, Pr) no están definidas, y salen como `—`.

## Saturación: una sola propiedad

<details>
<summary><b>Ver la salida de <code>sextant thermo agua P=10</code></b></summary>

```console
$ sextant thermo agua P=10
Water · saturación · referencia IAPWS
    líquido (f)   vapor (g)       fg  unidad
T        179.88      179.88           °C
P            10          10           bar
h        762.52      2777.1   2014.6  kJ/kg
s        2.1381       6.585    4.447  kJ/kg·K
v     0.0011272     0.19436  0.19323  m³/kg
u        761.39      2582.7   1821.4  kJ/kg
ρ        887.13       5.145           kg/m³
cp       4.4045      2.7114           kJ/kg·K
μ    0.00015049  1.4981e-05           Pa·s
k       0.67133    0.034812           W/m·K
Pr      0.98733      1.1668
σ = 0.042065 N/m
```
</details>

Las mezclas zeotrópicas tienen **deslizamiento** (*glide*): a una misma presión, el líquido empieza a hervir (punto de burbuja) a menos temperatura de la que necesita el vapor para empezar a condensar (punto de rocío). Sextant lo muestra:

```console
$ sextant thermo R454B P=5
R454B · saturación · referencia CoolProp por defecto · aproximado (reglas de mezcla)
    líquido (f)   vapor (g)        fg  unidad
T       -12.798     -11.391            °C
...
deslizamiento = 1.4069 K
```

## Tablas tipo Çengel

Tablas con el rango y el paso que quieras (hasta 200 filas). La fila «sat» es la de saturación a esa presión; las filas por encima del punto crítico se saltan y se indican al pie.

```console
sextant table agua satT 0 100 10                    # saturación por temperatura (como la A-4)
sextant table agua satP 1 10 1                      # saturación por presión (A-5)
sextant table agua sobrecalentado 200 600 50 P=10   # vapor sobrecalentado (A-6)
sextant table agua liquido 20 260 20 P=5MPa         # líquido comprimido (A-7)
sextant tabla R134a satT -40 40 5                   # cualquier fluido (alias: tabla)
```

<details>
<summary><b>Ver la salida de <code>sextant table R134a satT -20 10 10</code></b></summary>

```console
$ sextant table R134a satT -20 10 10
R134a · Saturación por temperatura · referencia ASHRAE
  T       P          vf        vg      uf     ufg      ug      hf     hfg      hg       sf      sfg       sg
 °C     bar       m³/kg     m³/kg   kJ/kg   kJ/kg   kJ/kg   kJ/kg   kJ/kg   kJ/kg  kJ/kg·K  kJ/kg·K  kJ/kg·K
-20  1.3273  0.00073623   0.14739  25.394  193.45  218.85  25.492  212.92  238.41  0.10464  0.84108  0.94571
-10   2.006  0.00075351   0.09959  38.401  186.14  224.54  38.553  205.97  244.52  0.15504   0.7827  0.93774
  0   2.928  0.00077233  0.069309   51.63  178.54  230.17  51.856   198.6  250.46  0.20439  0.72709  0.93148
 10  4.1461  0.00079305  0.049442  65.104  170.57  235.68  65.433  190.74  256.17  0.25286  0.67364   0.9265
```
</details>

En las mezclas con deslizamiento, la T o la P salen en dos columnas: burbuja (f) y rocío (g).

## Referencia de entalpía y entropía

h y s no tienen un cero absoluto: cada tabla los mide desde un estado de referencia, y cada salida de Sextant dice cuál usa.

| Referencia | Definición | Se usa en |
|---|---|---|
| **ASHRAE** (por defecto) | h = 0 y s = 0 en el líquido saturado a −40 °C | Çengel y tablas americanas |
| **IIR** | h = 200 kJ/kg y s = 1 kJ/kg·K en el líquido saturado a 0 °C | apuntes europeos y diagramas de fabricantes |
| **NBP** | h = 0 y s = 0 en el líquido saturado a 1 atm | |
| **IAPWS** | la del agua (líquido en el punto triple) | siempre en el agua |

Se cambia con `--ref IIR` en la CLI, con el selector de la pantalla de Termodinámica o con `estado('R134a', 'IIR', …)` en la Hoja. Cuando una referencia no se puede aplicar a un fluido (por ejemplo, ASHRAE en R14, cuyo punto crítico está por debajo de −40 °C), se usa la de CoolProp y se indica. Las mezclas sin modelo propio salen marcadas como «aproximado (reglas de mezcla)».

## Termodinámica en la Hoja

| Escribe | Resultado |
|---|---|
| `agua(P=10, T=300)` | la tabla del estado |
| `h1 = agua(P=10, T=300).h` | `3051.6 kJ/kg` |
| `h1 - sat(P=10).liquid.h` | `2289.1 kJ/kg` (las unidades se mantienen al operar) |
| `sat('R134a', T=-10).vapor.h` | `244.52 kJ/kg` |
| `estado('R410A', P=10 [bar], T=40 [C])` | cualquier fluido |
| `estado('R134a', 'IIR', T=0, x=0).h` | `200 kJ/kg` (otra referencia) |
| `tabla('agua', 'satT', 0, 100, 10)` | una tabla tipo Çengel |
| `ans.hg[3]` | un valor de esa tabla (columna `hg`, cuarta fila) |
| `diagrama(e1, e2, 'T-s')` | el diagrama con los estados numerados (`file='ts.pdf'` lo exporta) |
| `diagrama('p-h', fluid='R134a')` | solo la campana, sin estados |

## Gas ideal

!!! formula "En fórmulas"

    $$P\,v = R\,T \qquad h_2 - h_1 = \int_{T_1}^{T_2} c_p(T)\,\mathrm{d}T \qquad s_2 - s_1 = \int_{T_1}^{T_2} \frac{c_p(T)}{T}\,\mathrm{d}T - R\,\ln\frac{P_2}{P_1}$$

`gas_ideal` calcula un estado con P·v = R·T y **cp variable**: h, u y cp dependen solo de la temperatura, como en las tablas de aire de los libros. Los datos del gas los da CoolProp.

```console
$ sextant calc "gas_ideal('aire', T=300, P=1)"
Air · gas ideal · referencia CoolProp por defecto
T   300      °C
P   1        bar
h   705.3    kJ/kg
s   4.5505   kJ/kg·K
v   1.6452   m³/kg
u   540.77   kJ/kg
cp  1.0448   kJ/kg·K
cv  0.75771  kJ/kg·K
γ   1.3788
R   0.28705  kJ/kg·K
ρ   0.60782  kg/m³
c   476.29   m/s
h, u y s dependen de la referencia: compara diferencias, no valores sueltos
```

| Escribe | Resultado |
|---|---|
| `gas_ideal('aire', T=1100, P=1).h - gas_ideal('aire', T=20, P=1).h` | `1189.9 kJ/kg` |
| `gas_ideal('aire', T=1100, P=1).cp` | `1.1972 kJ/kg·K` (a 20 °C es 1.0045) |
| `e1 = gas_ideal('aire', T=20, P=1)` y `gas_ideal('aire', P=10, s=e1.s).T` | `288.28 °C`: compresión isentrópica de 1 a 10 bar |

- **Datos:** dos entre `T P h s u v rho`. De T, h y u, solo una, porque en un gas ideal dependen unas de otras. No hay título x.
- **Rango:** el de temperaturas de CoolProp para cada fluido; el aire llega a 1727 °C (2000 K). Fuera de él sale un error.
- **Mezclas:** no admite las aproximadas, como R454B.

### Cuándo vale el gas ideal

A baja presión, o lejos de la saturación, da casi lo mismo que `estado`. Con agua a 300 °C se ve cómo se separan al subir la presión:

| P | v, `gas_ideal` | v, `estado` | h, `gas_ideal` | h, `estado` |
|---|---|---|---|---|
| 0.1 bar | 26.452 m³/kg | 26.446 m³/kg | 3077 kJ/kg | 3076.7 kJ/kg |
| 10 bar | 0.26452 m³/kg | 0.25799 m³/kg | 3077 kJ/kg | 3051.6 kJ/kg |
| 80 bar | 0.033065 m³/kg | 0.024279 m³/kg | 3077 kJ/kg | 2786.5 kJ/kg |

Si el fluido real es líquido en esas condiciones (T por debajo de la crítica y P por encima de la de saturación), el resultado sale con un aviso, en la Hoja, en el menú `Ctrl+F` y en la línea de comandos:

```console
$ sextant calc "gas_ideal('agua', T=20, P=10).h"
2538.7 kJ/kg
⚠ el fluido real es líquido en estas condiciones: el modelo de gas ideal no vale
```

En la Hoja, la línea lleva un `⚠` delante y el texto completo sale en el panel de abajo. El aviso solo detecta el líquido: con vapor a alta presión, como el de la tabla, no sale nada. Si dudas, compara con `estado`.

`diagrama` admite estados de gas ideal, pero la campana y las isolíneas que dibuja son las del fluido real, y el título lo dice: «con estados de gas ideal». Con aire apenas se nota; con agua a alta presión, el punto se sale de su isobara.

### Ejemplo: un ciclo Brayton

[`brayton.sx`](https://github.com/Dacongan/sextant/blob/main/examples/brayton.sx) es una turbina de gas con aire de 1 a 10 bar, 1100 °C a la entrada de la turbina y rendimientos isentrópicos de 0.82 en el compresor y 0.87 en la turbina. `Ctrl+R` da un rendimiento del 31.434 %, un trabajo neto de 269.21 kJ/kg y el diagrama T-s.

Como con `estado`, una incógnita que entra en `gas_ideal` puede necesitar un valor inicial con su unidad: `h3 ~ 700 [kJ/kg]`.

## Ciclos

Un ciclo se escribe en un archivo `.sxt`, con sus equipos y las tuberías que los unen, y se resuelve en la terminal:

```
sextant solve rankine_recalentamiento.sxt
```

```
   P [bar]  T [°C]  h [kJ/kg]  s [kJ/kg·K]                     x
1     0.08  41.509     173.84      0.59249                     0
2       80  42.234      183.9      0.59887    líquido comprimido
3       80     480     3349.6       6.6613  vapor sobrecalentado
...
η        35.057 %
ṁ        77.39 kg/s
```

```json
{
"sextant_cycle": 1,
"fluid": "Water",
"power": "100 [MW]",
"elements": [
{"kind": "pump", "name": "B", "eta": "0.8"},
{"kind": "boiler", "name": "Caldera"},
{"kind": "turbine", "name": "T", "eta": "0.85"},
{"kind": "condenser", "name": "Cond"},
{"kind": "pipe", "start": "Cond", "end": "B", "x": "0"},
{"kind": "pipe", "start": "B", "end": "Caldera"},
{"kind": "pipe", "start": "Caldera", "end": "T", "P": "80 [bar]", "T": "480 [C]"},
{"kind": "pipe", "start": "T", "end": "Cond", "P": "0.08 [bar]"}
]
}
```

- **Equipos** (`kind`): `turbine`, `compressor` y `pump`, con `eta` (rendimiento isentrópico) o `W`; `boiler`, `reheater`, `evaporator`, `condenser` y `cooler` (enfriador de un gas), con `Q` si se conoce; y `valve`. Cada uno tiene una entrada y una salida.
- **Una tubería es un estado**: `P`, `T`, `x`, `h`, `s` y el caudal `m`. Se numeran solas siguiendo el fluido, con el 1 a la entrada de la bomba o del compresor; `"number": 3` lo cambia. Sin `start` o sin `end`, el ciclo es abierto.
- **Del ciclo entero**: `fluid`; `"ideal": true` para un gas ideal con cp variable, o `"cp": "1.005 [kJ/kg-K]", "gamma": "1.4"` para uno con cp constante; y `power`, `eta`, `EER` o `COP` si son datos.
- **Signos**: W > 0 si lo da el fluido y Q > 0 si entra en él.
- **Sin dar nada más**, los equipos de calor no pierden presión, y turbinas, compresores, bombas y válvulas son adiabáticos. Si escribes una presión distinta a cada lado de una caldera, hay pérdida.
- **Si falta o sobra un dato, dice cuál**. Sin caudal ni potencia, todo sale por kg de fluido.
- **También al revés**: da el rendimiento y quita una presión, y la busca entre 0.01 y 1000 bar (una temperatura, entre −60 y 1200 °C). Si la cumplen dos valores, salen los dos. Solo busca un dato a la vez.
- **Avisa de lo imposible**: una turbina en la que baja la entropía, una bomba a la que le entra vapor.
- En una bomba, `"incompressible": true` calcula el trabajo ideal con v·ΔP en lugar de h₂ₛ − h₁.

Las ecuaciones de cada equipo:

| Equipo | Ecuaciones |
|---|---|
| Turbina | $h_2 = h_1 - \eta\,(h_1 - h_{2s})$ |
| Compresor y bomba | $h_2 = h_1 + (h_{2s} - h_1)/\eta$ |
| Equipos de calor | $q = h_2 - h_1$, $P_2 = P_1$ |
| Válvula | $h_2 = h_1$ |

Con cp constante, $h = c_p\,T$ y $T_{2s} = T_1\,(P_2/P_1)^{(\gamma-1)/\gamma}$, con T en kelvin; la entropía se cuenta desde 0 °C y 1 bar.
