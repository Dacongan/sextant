# Unidades

Las magnitudes físicas llevan unidades ([Pint](https://pint.readthedocs.io)). Puedes escribir el número solo (y se toma la unidad habitual) o con su unidad:

| Magnitud | Sin unidad | Con unidad |
|---|---|---|
| Temperatura | °C | `300C`, `573K`, `212F`, `-10 C` (`C` y `F` son grados, no culombios ni faradios) |
| Presión (Termo) | bar | `1MPa`, `101.325 kPa`, `1 atm`, `14.7 psi` |
| Presión (Psicro) | kPa | `95kPa`, `1 atm` |
| h, u | kJ/kg | `3051 kJ/kg` |
| s | kJ/kg·K | `7.12 kJ/kg·K` (todo lo que va tras la barra divide) |
| v | m³/kg | `0.258 m^3/kg` |
| Caudal (Psicro) | kg/s de aire seco | `10 m^3/min`, `3000 m^3/h`, `2 kg/s` |

También se admite la coma decimal: `2,5 bar`. En la Hoja, las unidades van entre corchetes (`P = 2.5 [bar]`), los resultados con unidades se pueden operar entre sí (`h1 - h2`) y se cambian de unidad con un corchete detrás: `h1 [Btu/lb]`.
