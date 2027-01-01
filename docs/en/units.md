# Units

Physical quantities have units ([Pint](https://pint.readthedocs.io)). You can write just the number (and the usual unit is assumed) or the number with its unit:

| Quantity | Without unit | With unit |
|---|---|---|
| Temperature | °C | `300C`, `573K`, `212F`, `-10 C` (`C` and `F` are degrees, not coulombs or farads) |
| Pressure (Thermo) | bar | `1MPa`, `101.325 kPa`, `1 atm`, `14.7 psi` |
| Pressure (Psychro) | kPa | `95kPa`, `1 atm` |
| h, u | kJ/kg | `3051 kJ/kg` |
| s | kJ/kg·K | `7.12 kJ/kg·K` (everything after the slash divides) |
| v | m³/kg | `0.258 m^3/kg` |
| Flow (Psychro) | kg/s of dry air | `10 m^3/min`, `3000 m^3/h`, `2 kg/s` |

The decimal comma is accepted too: `2,5 bar`. In the Sheet, units go in brackets (`P = 2.5 [bar]`), results with units can be combined with each other (`h1 - h2`) and their unit is changed with a bracket after them: `h1 [Btu/lb]`.

If the units cancel out, only the number is shown: `30 [kW]/(500 [W])` gives `60`. Ratios of lengths, masses or moles keep theirs (`1.5 mm/m`, `5 g/kg`).

## Changing units

| I want to | Type | Result |
|---|---|---|
| see a value in another unit | `h1 [Btu/lb]` | `1203.8 Btu/lb` |
| multiply by the factor, as in EES | `h1*convert('kJ/kg', 'Btu/lb')` | `1203.8 Btu/lb` |
| get only the factor | `convert('ft^2', 'in^2')` | `144 in²/ft²` |
| change the scale of a temperature | `converttemp('C', 'F', 25)` | `77 °F` |
| look something up in the terminal | `sextant units "250 MPa" ksi` | `36.259 ksi` |

- **The factor carries its units**, unlike in EES. So `m*v^2/2*convert('m^2/s^2', 'kJ/kg')` gives the result in kJ, and the value is still right even if the starting unit is not that of the variable.
- If the variable is in another unit, some units are left unsimplified: with `P` in bar, `P*convert('kPa', 'psi')` comes out in `bar·psi/kPa`. A bracket at the end fixes it: `P*convert('kPa', 'psi') [psi]`.
- Temperatures in °C and °F are not converted by multiplying: `convert('C', 'F')` gives an error that points to `converttemp`. In `converttemp`, `F` is Fahrenheit.

## Engineering units

All those of [Pint](https://github.com/hgrecco/pint/blob/master/pint/default_en.txt) work, with their prefixes, and these as well:

| Quantity | Units |
|---|---|
| Pressure | `bar` `bara` `kPa` `MPa` `N/mm2` `psi` `psia` `ksi` `atm` `mmHg` `inHg` `mca` `mmca` `inH2O` `kp/cm2` `kgf/cm2` |
| Force and torque | `N` `kN` `kgf` `kp` `lbf` `kip` · `Nm` `kNm` `kgm` `lbf·ft` |
| Energy | `kJ` `kWh` `kcal` `Btu` `MMBtu` `therm` `tep` `toe` `frig` |
| Power | `kW` `hp` `CV` `PS` `Btu/h` `kcal/h` `frig/h` `TR` |
| Flow | `m3/h` `L/s` `lpm` `gpm` `cfm` `kg/s` `lbm/h` |
| Length, area and volume | `mm` `in` `ft` `mi` `nmi` · `cm2` `ha` · `m3` `L` `gal` `galUK` `bbl` `ft3` · `cm4` |
| Speed | `m/s` `km/h` `mph` `kn` `nudos` · `rpm` `rev` `rad/s` |
| Mass and amount | `kg` `t` `lb` `lbm` `slug` `ton` · `mol` `kmol` `lbmol` · `ppm` `ppb` |
| Heat | `kJ/kg-K` `Btu/lb-R` `W/m-K` `W/m2-K` `Btu/h-ft2-R` · `clo` `met` |
| Viscosity | `Pa·s` `cP` `St` `cSt` |
| Temperature | `C` `ºF` `K` `R` · differences: `ΔC` `ΔF` |

- The exponent can be written next to the unit (`m3/h`), and the hyphen multiplies as in EES (`kJ/kg-K`). Everything after the first slash divides: `kJ/kg/K` is the same as `kJ/kg·K`.
- **Gauge pressures** (`barg`, `psig`…) give an error on purpose. Write the absolute one by adding the atmospheric pressure: `P = 3 [bar] + 1 [atm]`.
- `ton` is the US short ton (907 kg); the metric one is `t` or `tn`. `TR` is the ton of refrigeration, `bbl` the oil barrel (42 gallons) and `gal` the US gallon. `mca` is meters of water column, `tep` is the same as `toe` and `frig` is the frigorie (1 kcal of cooling).
