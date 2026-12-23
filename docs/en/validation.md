# Accuracy: checked against Çengel

The tests compare each result with values from the tables and solved examples in Çengel. Some of them:

The edition and page columns are pending: the author fills them in with the book at hand.

| Check | Edition | Page | Sextant | Book |
|---|---|---|---|---|
| Water at 1 MPa and 300 °C: h (Table A-6) |  |  | 3051.6 kJ/kg | 3051.6 kJ/kg |
| Saturated water at 10 bar: T (A-5) |  |  | 179.88 °C | 179.88 °C |
| Saturated water at 100 °C: P (A-4) |  |  | 101.42 kPa | 101.42 kPa |
| Water at 5 MPa and 20 °C: h (A-7) |  |  | 88.61 kJ/kg | 88.61 kJ/kg |
| Saturated R134a at −10 °C: hg (A-11) |  |  | 244.52 kJ/kg | 244.51 kJ/kg |
| Cooling coil, ex. 14-8: condensed water |  |  | 0.131 kg/min | 0.131 kg/min |
| Cooling coil, ex. 14-8: heat removed |  |  | 512 kJ/min | 511 kJ/min |
| Mixing of airstreams, ex. 14-10: T and RH |  |  | 18.9 °C, 89 % | 19.0 °C, 89 % |

The small differences in psychrometrics come from Çengel treating air as an ideal gas, while CoolProp uses a real-gas model.
