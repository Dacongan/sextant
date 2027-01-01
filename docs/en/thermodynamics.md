# Thermodynamics

Properties are calculated with [CoolProp](http://www.coolprop.org), with reference equations of state: **240 fluids**.

| Group | Examples |
|---|---|
| Water (2) | water (IAPWS-95, the reference formulation), heavy water |
| Air and gases (24) | air, nitrogen, oxygen, argon, helium, hydrogen, CO, CO₂, SF₆… |
| Natural refrigerants (6) | ammonia (R717), CO₂ (R744), propane (R290), isobutane (R600a), butane, propylene |
| HFO and HCFO refrigerants (12) | R1234yf, R1234ze(E), R1233zd(E), R1336mzz(Z)… |
| Chlorine-free refrigerants, HFC and PFC (19) | R134a, R32, R125, R143a, R245fa… |
| Chlorinated refrigerants, CFC and HCFC (13) | R22, R12, R11, R123, R141b… |
| Blends with their own model (4) | R404A, R407C, R410A, R507A |
| Approximate blends (103) | R448A, R449A, R452A, R454B, R454C, R455A, R513A… |
| Hydrocarbons (32) | methane, ethane, propane, butane, benzene, toluene… |
| Siloxanes (8) | D4, D5, D6, MM, MDM… (ORC cycles) |
| Other fluids (22) | ethanol, methanol, acetone, diethyl ether… |

The refrigerant and hydrocarbon groups come from the chemical formula given by CoolProp. Some fluids are in two groups: CO₂ in gases and in natural refrigerants, and propane in natural refrigerants and in hydrocarbons.

Names are accepted in upper or lower case, with or without a hyphen (`r134a`, `R-134a`), in English or Spanish (`water`, `agua`, `ammonia`, `amoníaco`) or by their R number (`R717`). `sextant thermo --list` shows them all.

In the Thermodynamics screen and in the state form of the function menu (`Ctrl+F`), the **Catalog** button or `Ctrl+L` opens the list by groups. It is filtered as you type, by CoolProp name, in Spanish or by R number (`R744` finds CO₂), and `Enter` puts the chosen substance in the box.

## A state: any two properties

```console
$ sextant thermo water P=10bar T=300C
Water · superheated vapor · reference IAPWS
         value  unit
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

- **Properties you can give:** `T P h s u v rho x`. CoolProp does not support the pairs T-u, h-u or s-u.
- **Phase:** compressed liquid, saturated liquid, saturated mixture, saturated vapor, superheated vapor or supercritical fluid.
- **Inside the dome:** cp, cv, the speed of sound and the transport properties (μ, k, Pr) are not defined, and show as `—`.

## Saturation: a single property

<details>
<summary><b>See the output of <code>sextant thermo water P=10</code></b></summary>

```console
$ sextant thermo water P=10
Water · saturation · reference IAPWS
    liquid (f)   vapor (g)       fg  unit
T       179.88      179.88           °C
P           10          10           bar
h       762.52      2777.1   2014.6  kJ/kg
s       2.1381       6.585    4.447  kJ/kg·K
v    0.0011272     0.19436  0.19323  m³/kg
u       761.39      2582.7   1821.4  kJ/kg
ρ       887.13       5.145           kg/m³
cp      4.4045      2.7114           kJ/kg·K
μ   0.00015049  1.4981e-05           Pa·s
k      0.67133    0.034812           W/m·K
Pr     0.98733      1.1668
σ = 0.042065 N/m
```
</details>

Zeotropic blends have a **glide**: at the same pressure, the liquid starts to boil (bubble point) at a lower temperature than the one at which the vapor starts to condense (dew point). Sextant shows it:

```console
$ sextant thermo R454B P=5
R454B · saturation · reference CoolProp default · approximate (mixing rules)
    liquid (f)   vapor (g)        fg  unit
T      -12.798     -11.391            °C
...
glide = 1.4069 K
```

## Çengel-style tables

Tables with the range and step you want (up to 200 rows). The "sat" row is the saturation one at that pressure; rows above the critical point are skipped and noted at the foot.

```console
sextant table water satT 0 100 10                    # saturation by temperature (like A-4)
sextant table water satP 1 10 1                      # saturation by pressure (A-5)
sextant table water superheated 200 600 50 P=10      # superheated vapor (A-6)
sextant table water liquid 20 260 20 P=5MPa          # compressed liquid (A-7)
sextant table R134a satT -40 40 5                    # any fluid
```

<details>
<summary><b>See the output of <code>sextant table R134a satT -20 10 10</code></b></summary>

```console
$ sextant table R134a satT -20 10 10
R134a · Saturation by temperature · reference ASHRAE
  T       P          vf        vg      uf     ufg      ug      hf     hfg      hg       sf      sfg       sg
 °C     bar       m³/kg     m³/kg   kJ/kg   kJ/kg   kJ/kg   kJ/kg   kJ/kg   kJ/kg  kJ/kg·K  kJ/kg·K  kJ/kg·K
-20  1.3273  0.00073623   0.14739  25.394  193.45  218.85  25.492  212.92  238.41  0.10464  0.84108  0.94571
-10   2.006  0.00075351   0.09959  38.401  186.14  224.54  38.553  205.97  244.52  0.15504   0.7827  0.93774
  0   2.928  0.00077233  0.069309   51.63  178.54  230.17  51.856   198.6  250.46  0.20439  0.72709  0.93148
 10  4.1461  0.00079305  0.049442  65.104  170.57  235.68  65.433  190.74  256.17  0.25286  0.67364   0.9265
```
</details>

In blends with glide, T or P appears in two columns: bubble (f) and dew (g).

## Enthalpy and entropy reference

h and s have no absolute zero: each table measures them from a reference state, and every Sextant output says which one it uses.

| Reference | Definition | Used in |
|---|---|---|
| **ASHRAE** (default) | h = 0 and s = 0 for the saturated liquid at −40 °C | Çengel and American tables |
| **IIR** | h = 200 kJ/kg and s = 1 kJ/kg·K for the saturated liquid at 0 °C | European course notes and manufacturers' diagrams |
| **NBP** | h = 0 and s = 0 for the saturated liquid at 1 atm | |
| **IAPWS** | that of water (liquid at the triple point) | always for water |

You change it with `--ref IIR` in the CLI, with the selector of the Thermodynamics screen or with `state('R134a', 'IIR', …)` in the Sheet. When a reference cannot be applied to a fluid (for example, ASHRAE for R14, whose critical point is below −40 °C), CoolProp's own is used and noted. Blends without their own model are marked as "approximate (mixing rules)".

## Thermodynamics in the Sheet

| Type | Result |
|---|---|
| `water(P=10, T=300)` | the table of the state |
| `h1 = water(P=10, T=300).h` | `3051.6 kJ/kg` |
| `h1 - sat(P=10).liquid.h` | `2289.1 kJ/kg` (units are kept in operations) |
| `sat('R134a', T=-10).vapor.h` | `244.52 kJ/kg` |
| `state('R410A', P=10 [bar], T=40 [C])` | any fluid |
| `state('R134a', 'IIR', T=0, x=0).h` | `200 kJ/kg` (another reference) |
| `table('water', 'satT', 0, 100, 10)` | a Çengel-style table |
| `ans.hg[3]` | a value of that table (column `hg`, fourth row) |
| `diagram(s1, s2, 'T-s')` | the diagram with the numbered states (`file='ts.pdf'` exports it) |
| `diagram('p-h', fluid='R134a')` | only the dome, without states |

## Ideal gas

!!! formula "In formulas"

    $$P\,v = R\,T \qquad h_2 - h_1 = \int_{T_1}^{T_2} c_p(T)\,\mathrm{d}T \qquad s_2 - s_1 = \int_{T_1}^{T_2} \frac{c_p(T)}{T}\,\mathrm{d}T - R\,\ln\frac{P_2}{P_1}$$

`ideal_gas` computes a state with P·v = R·T and **variable cp**: h, u and cp depend only on temperature, as in the air tables of textbooks. The gas data come from CoolProp.

```console
$ sextant calc "ideal_gas('air', T=300, P=1)"
Air · ideal gas · reference CoolProp default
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
h, u and s depend on the reference: compare differences, not single values
```

| Type | Result |
|---|---|
| `ideal_gas('air', T=1100, P=1).h - ideal_gas('air', T=20, P=1).h` | `1189.9 kJ/kg` |
| `ideal_gas('air', T=1100, P=1).cp` | `1.1972 kJ/kg·K` (at 20 °C it is 1.0045) |
| `s1 = ideal_gas('air', T=20, P=1)` and `ideal_gas('air', P=10, s=s1.s).T` | `288.28 °C`: isentropic compression from 1 to 10 bar |

- **Data:** two of `T P h s u v rho`. Only one of T, h and u, because in an ideal gas they depend on each other. There is no quality x.
- **Range:** CoolProp's temperature range for each fluid; air goes up to 1727 °C (2000 K). Outside it you get an error.
- **Blends:** the approximate ones, such as R454B, are not accepted.

### When the ideal gas is good enough

At low pressure, or far from saturation, it gives almost the same as `state`. Water at 300 °C shows how they drift apart as the pressure rises:

| P | v, `ideal_gas` | v, `state` | h, `ideal_gas` | h, `state` |
|---|---|---|---|---|
| 0.1 bar | 26.452 m³/kg | 26.446 m³/kg | 3077 kJ/kg | 3076.7 kJ/kg |
| 10 bar | 0.26452 m³/kg | 0.25799 m³/kg | 3077 kJ/kg | 3051.6 kJ/kg |
| 80 bar | 0.033065 m³/kg | 0.024279 m³/kg | 3077 kJ/kg | 2786.5 kJ/kg |

If the real fluid is liquid under those conditions (T below the critical one and P above the saturation pressure), the result comes with a warning, in the Sheet, in the `Ctrl+F` menu and on the command line:

```console
$ sextant calc "ideal_gas('water', T=20, P=10).h"
2538.7 kJ/kg
⚠ the real fluid is liquid under these conditions: the ideal-gas model does not apply
```

In the Sheet, the line starts with `⚠` and the full text appears in the panel below. The warning only detects liquid: with high-pressure steam, like that in the table, nothing appears. If in doubt, compare with `state`.

`diagram` accepts ideal-gas states, but the dome and the isolines it draws are those of the real fluid, and the title says so: "with ideal-gas states". With air you can hardly tell; with water at high pressure, the point falls off its isobar.

### Example: a Brayton cycle

[`brayton.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/brayton.sx) is an air gas turbine from 1 to 10 bar, with 1100 °C at the turbine inlet and isentropic efficiencies of 0.82 in the compressor and 0.87 in the turbine. `Ctrl+R` gives an efficiency of 31.434 %, a net work of 269.21 kJ/kg and the T-s diagram.

As with `state`, an unknown that goes into `ideal_gas` may need a guess value with its unit: `h3 ~ 700 [kJ/kg]`.

## Cycles

A cycle is written in an `.sxt` file, with its devices and the pipes that join them, and it is solved in the terminal:

```
sextant solve rankine_reheat.sxt
```

```
   P [bar]  T [°C]  h [kJ/kg]  s [kJ/kg·K]                  x
1     0.08  41.509     173.84      0.59249                  0
2       80  42.234      183.9      0.59887  compressed liquid
3       80     480     3349.6       6.6613  superheated vapor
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
{"kind": "pump", "name": "P", "eta": "0.8"},
{"kind": "boiler", "name": "Boiler"},
{"kind": "turbine", "name": "T", "eta": "0.85"},
{"kind": "condenser", "name": "Cond"},
{"kind": "pipe", "start": "Cond", "end": "P", "x": "0"},
{"kind": "pipe", "start": "P", "end": "Boiler"},
{"kind": "pipe", "start": "Boiler", "end": "T", "P": "80 [bar]", "T": "480 [C]"},
{"kind": "pipe", "start": "T", "end": "Cond", "P": "0.08 [bar]"}
]
}
```

- **Devices** (`kind`): `turbine`, `compressor` and `pump`, with `eta` (isentropic efficiency) or `W`; `boiler`, `reheater`, `evaporator`, `condenser` and `cooler` (for a gas), with `Q` if it is known; and `valve`. Each one has one inlet and one outlet.
- **A pipe is a state**: `P`, `T`, `x`, `h`, `s` and the flow rate `m`. They number themselves following the fluid, with 1 at the inlet of the pump or the compressor; `"number": 3` changes it. Without `start` or without `end`, the cycle is open.
- **Of the whole cycle**: `fluid`; `"ideal": true` for an ideal gas with variable cp, or `"cp": "1.005 [kJ/kg-K]", "gamma": "1.4"` for one with constant cp; and `power`, `eta`, `EER` or `COP` if they are data.
- **Signs**: W > 0 if the fluid gives it and Q > 0 if it goes into the fluid.
- **With nothing else given**, the heat devices lose no pressure, and turbines, compressors, pumps and valves are adiabatic. If you write a different pressure on each side of a boiler, there is a loss.
- **If a datum is missing or there is one too many, it says which**. Without a flow rate or a power, everything comes out per kg of fluid.
- **Also backwards**: give the efficiency and remove a pressure, and it is searched for between 0.01 and 1000 bar (a temperature, between −60 and 1200 °C). If two values satisfy it, both come out. It only searches for one datum at a time.
- **It warns about the impossible**: a turbine in which the entropy falls, a pump that takes in vapour.
- In a pump, `"incompressible": true` calculates the ideal work with v·ΔP instead of h₂ₛ − h₁.

The equations of each device:

| Device | Equations |
|---|---|
| Turbine | $h_2 = h_1 - \eta\,(h_1 - h_{2s})$ |
| Compressor and pump | $h_2 = h_1 + (h_{2s} - h_1)/\eta$ |
| Heat devices | $q = h_2 - h_1$, $P_2 = P_1$ |
| Valve | $h_2 = h_1$ |

With constant cp, $h = c_p\,T$ and $T_{2s} = T_1\,(P_2/P_1)^{(\gamma-1)/\gamma}$, with T in kelvin; entropy is counted from 0 °C and 1 bar.
