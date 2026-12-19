# Precisión: comprobado contra Çengel

Los tests comparan cada resultado con valores de las tablas y los ejemplos resueltos de Çengel. Algunos de ellos:

Las columnas de edición y página están pendientes: las completa el autor con el libro delante.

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
