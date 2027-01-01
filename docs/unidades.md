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

Si las unidades se anulan, sale solo el número: `30 [kW]/(500 [W])` da `60`. Las proporciones de longitudes, masas o moles conservan la suya (`1.5 mm/m`, `5 g/kg`).

## Cambiar de unidad

| Quiero | Escribe | Resultado |
|---|---|---|
| ver un valor en otra unidad | `h1 [Btu/lb]` | `1203.8 Btu/lb` |
| multiplicar por el factor, como en EES | `h1*convert('kJ/kg', 'Btu/lb')` | `1203.8 Btu/lb` |
| el factor solo | `convert('ft^2', 'in^2')` | `144 in²/ft²` |
| pasar una temperatura de escala | `converttemp('C', 'F', 25)` | `77 °F` |
| una consulta rápida en la terminal | `sextant units "250 MPa" ksi` | `36.259 ksi` |

- **El factor lleva sus unidades**, a diferencia de EES. Así, `m*v^2/2*convert('m^2/s^2', 'kJ/kg')` da el resultado en kJ, y el valor sigue siendo correcto aunque la unidad de partida no sea la de la variable.
- Si la variable está en otra unidad, quedan unidades sin simplificar: con `P` en bar, `P*convert('kPa', 'psi')` sale en `bar·psi/kPa`. Un corchete al final lo arregla: `P*convert('kPa', 'psi') [psi]`.
- Las temperaturas en °C y °F no se convierten multiplicando: `convert('C', 'F')` da un error que remite a `converttemp`. En `converttemp`, `F` es Fahrenheit.

## Unidades de ingeniería

Valen todas las de [Pint](https://github.com/hgrecco/pint/blob/master/pint/default_en.txt), con sus prefijos, y además estas:

| Magnitud | Unidades |
|---|---|
| Presión | `bar` `bara` `kPa` `MPa` `N/mm2` `psi` `psia` `ksi` `atm` `mmHg` `inHg` `mca` `mmca` `inH2O` `kp/cm2` `kgf/cm2` |
| Fuerza y par | `N` `kN` `kgf` `kp` `lbf` `kip` · `Nm` `kNm` `kgm` `lbf·ft` |
| Energía | `kJ` `kWh` `kcal` `Btu` `MMBtu` `therm` `tep` `toe` `frig` |
| Potencia | `kW` `hp` `CV` `PS` `Btu/h` `kcal/h` `frig/h` `TR` |
| Caudal | `m3/h` `L/s` `lpm` `gpm` `cfm` `kg/s` `lbm/h` |
| Longitud, área y volumen | `mm` `in` `ft` `mi` `nmi` · `cm2` `ha` · `m3` `L` `gal` `galUK` `bbl` `ft3` · `cm4` |
| Velocidad | `m/s` `km/h` `mph` `kn` `nudos` · `rpm` `rev` `rad/s` |
| Masa y cantidad | `kg` `t` `lb` `lbm` `slug` `ton` · `mol` `kmol` `lbmol` · `ppm` `ppb` |
| Calor | `kJ/kg-K` `Btu/lb-R` `W/m-K` `W/m2-K` `Btu/h-ft2-R` · `clo` `met` |
| Viscosidad | `Pa·s` `cP` `St` `cSt` |
| Temperatura | `C` `ºF` `K` `R` · saltos: `ΔC` `ΔF` |

- El exponente puede ir pegado (`m3/h`), y el guion multiplica como en EES (`kJ/kg-K`). Todo lo que va tras la primera barra divide: `kJ/kg/K` es lo mismo que `kJ/kg·K`.
- **Presiones manométricas** (`barg`, `psig`…): dan un error a propósito. Escribe la absoluta sumando la atmosférica: `P = 3 [bar] + 1 [atm]`.
- `ton` es la tonelada corta de EE. UU. (907 kg); la métrica es `t` o `tn`. `TR` es la tonelada de refrigeración, `bbl` el barril de petróleo (42 galones) y `gal` el galón de EE. UU.
