# Psicrometría

Aire húmedo con CoolProp: modelo de gas real, válido también bajo cero (con escarcha) y a cualquier altitud.

```console
sextant psychro T=25 HR=50               # a 1 atm
sextant psychro T=30 Twb=22              # con la temperatura húmeda
sextant psychro T=25 HR=50 altitud=1500  # a 1500 m (atmósfera estándar ASHRAE)
sextant psicro T=20 W=8g/kg P=95kPa      # alias en español
```

<details>
<summary><b>Ver la salida completa de <code>sextant psychro T=30 HR=50</code></b></summary>

```console
$ sextant psychro T=30 HR=50
Aire húmedo
T               30          °C
T húmeda        22.001      °C
T rocío         18.451      °C
HR              50          %
W               0.013373    kg/kg a.s.
Ws              0.027333    kg/kg a.s.
μ (grado sat.)  0.48925
pv              2.1328      kPa
h               64.356      kJ/kg a.s.
v               0.87696     m³/kg a.s.
ρ               1.1556      kg/m³
cp              1.0317      kJ/kg a.s.·K
viscosidad      1.8564e-05  Pa·s
k               0.026588    W/m·K
P               101.33      kPa
```
</details>

- **Datos:** `T` (seca), `Twb` (húmeda), `Tdp` (rocío), `HR` (en %: `HR=50` o `HR=50 [%]`), `W` (kg de agua por kg de aire seco), `h` (kJ/kg a.s.) y `v` (m³/kg a.s.). Valen dos cualesquiera, salvo Twb con h o con v, y h con v.
- **«a.s.»** significa «por kg de aire seco», como en los diagramas psicrométricos.

## Procesos

Se calculan en la Hoja. El caudal sin unidad es kg/s de aire seco. Con unidad puede ser volumétrico, medido a la entrada: `10 [m^3/min]` o `3000 [m^3/h]`.

| Escribe | Calcula |
|---|---|
| `a = aire(T=30, HR=80)` | estado del aire húmedo |
| `proceso(a, aire(T=14, HR=100), 10 [m^3/min])` | balance entre dos estados cualesquiera |
| `sensible(a, 1, 40)` | calentamiento o enfriamiento sensible hasta 40 °C |
| `bateria(aire(T=30, HR=50), 1, 10, 0.1)` | batería de frío: ADP 10 °C y factor de bypass 0.1 |
| `humidificar(a, 1, HR=60)` | humidificación con vapor |
| `evaporativo(a, 1, efficiency=0.8)` | enfriamiento evaporativo (o `HR=90`) |
| `mezcla(a, 1, aire(T=14, HR=100), 2)` | mezcla adiabática de dos corrientes |
| `impulsion(aire(T=24, HR=50), 10, 3, 14)` | aire de impulsión a 14 °C para 10 kW sensibles y 3 kW latentes |
| `altitud(1500)` | presión atmosférica a 1500 m |

Por ejemplo, el ejemplo 14-8 de Çengel (aire a 30 °C y 80 % que sale saturado a 14 °C):

```console
$ sextant calc 'proceso(aire(T=30, HR=80), aire(T=14, HR=100), "10 m^3/min")'
Proceso
          entrada   salida
T         30        14        °C
HR        80        100       %
W         0.021676  0.010013  kg/kg a.s.
h         85.565    39.371    kJ/kg a.s.
T húmeda  27.091    14        °C
ṁ aire seco = 0.18761 kg/s   V entrada = 600 m³/h
Q sensible = -3.0771 kW   Q latente = -5.5893 kW   Q total = -8.5377 kW
agua = -7.8767 kg/h (condensada)   SHF = 0.35506
```

El signo indica el sentido: un Q negativo es calor retirado del aire, y un caudal de agua negativo es agua condensada. Si con una ADP y un factor de bypass dados la salida quedara sobresaturada (niebla), Sextant lo avisa en vez de dar un número sin sentido.
