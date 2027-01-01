# Psychrometrics

Moist air with CoolProp: a real-gas model, also valid below zero (with frost) and at any altitude.

```console
sextant psychro T=25 RH=50                # at 1 atm
sextant psychro T=30 Twb=22               # with the wet-bulb temperature
sextant psychro T=25 RH=50 altitude=1500  # at 1500 m (ASHRAE standard atmosphere)
sextant psychro T=20 W=8g/kg P=95kPa      # at another pressure
```

<details>
<summary><b>See the full output of <code>sextant psychro T=30 RH=50</code></b></summary>

```console
$ sextant psychro T=30 RH=50
Moist air
T                   30          °C
wet-bulb T          22.001      °C
dew-point T         18.451      °C
RH                  50          %
W                   0.013373    kg/kg d.a.
Ws                  0.027333    kg/kg d.a.
μ (degree of sat.)  0.48925
pv                  2.1328      kPa
h                   64.356      kJ/kg d.a.
v                   0.87696     m³/kg d.a.
ρ                   1.1556      kg/m³
cp                  1.0317      kJ/kg d.a.·K
viscosity           1.8564e-05  Pa·s
k                   0.026588    W/m·K
P                   101.33      kPa
```
</details>

- **Inputs:** `T` (dry bulb), `Twb` (wet bulb), `Tdp` (dew point), `RH` (in %: `RH=50` or `RH=50 [%]`), `W` (kg of water per kg of dry air), `h` (kJ/kg d.a.) and `v` (m³/kg d.a.). Any two will do, except Twb with h or with v, and h with v.
- **"d.a."** means "per kg of dry air", as on psychrometric charts.

## Processes

!!! formula "In formulas"

    With $\dot m_a$ of dry air, humidity ratio $W$ and $h_w$ the enthalpy of the water added or condensed:

    $$\dot m_w = \dot m_a\,(W_2 - W_1) \qquad \dot Q = \dot m_a\,(h_2 - h_1) - \dot m_w\,h_w \qquad \mathrm{SHF} = \frac{\dot Q_s}{\dot Q_s + \dot Q_l}$$

    Coil with bypass factor $BF$, and evaporative cooling with efficiency $\varepsilon$:

    $$h_2 = h_{ADP} + BF\,(h_1 - h_{ADP}) \qquad W_2 = W_{ADP} + BF\,(W_1 - W_{ADP})$$

    $$T_2 = T_1 - \varepsilon\,(T_1 - T_{wb})$$

They are calculated in the Sheet. A flow without a unit is in kg/s of dry air. With a unit it can be a volume flow, measured at the inlet: `10 [m^3/min]` or `3000 [m^3/h]`.

| Type | Calculates |
|---|---|
| `a = air(T=30, RH=80)` | state of moist air |
| `process(a, air(T=14, RH=100), 10 [m^3/min])` | balance between any two states |
| `sensible(a, 1, 40)` | sensible heating or cooling to 40 °C |
| `coil(air(T=30, RH=50), 1, 10, 0.1)` | cooling coil: ADP 10 °C and bypass factor 0.1 |
| `humidify(a, 1, RH=60)` | steam humidification |
| `evaporative(a, 1, efficiency=0.8)` | evaporative cooling (or `RH=90`) |
| `mix(a, 1, air(T=14, RH=100), 2)` | adiabatic mixing of two streams |
| `supply(air(T=24, RH=50), 10, 3, 14)` | supply air at 14 °C for 10 kW sensible and 3 kW latent |
| `altitude(1500)` | atmospheric pressure at 1500 m |

For instance, air at 30 °C and 80 % that leaves saturated at 14 °C:

```console
$ sextant calc 'process(air(T=30, RH=80), air(T=14, RH=100), "10 m^3/min")'
Process
            inlet     outlet
T           30        14        °C
RH          80        100       %
W           0.021676  0.010013  kg/kg d.a.
h           85.565    39.371    kJ/kg d.a.
wet-bulb T  27.091    14        °C
ṁ dry air = 0.18761 kg/s   V inlet = 600 m³/h
sensible Q = -3.0771 kW   latent Q = -5.5893 kW   total Q = -8.5377 kW
water = -7.8767 kg/h (condensed)   SHF = 0.35506
```

The sign gives the direction: a negative Q is heat removed from the air, and a negative water flow is condensed water. If the outlet would be supersaturated (fog) for a given ADP and bypass factor, Sextant says so instead of giving a meaningless number.
