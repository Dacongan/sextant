# Sheet functions

All Sextant functions are used by writing them on a line of the Sheet (or in `sextant calc "…"`). Here they are by category, the same ones as in the `Ctrl+F` menu, which writes them for you. The Spanish names work too: [the table at the end](#spanish-names) has them all.

## Units

`convert('kJ/kg', 'Btu/lb')` gives the factor to multiply by, as in EES, and `converttemp('C', 'F', 25)` converts temperatures. Examples and list of units in [Units](units.md#changing-units).

## Thermodynamics

`state`, `water`, `sat`, `table` and `diagram`: states and saturation of any CoolProp fluid, Çengel-style tables and diagrams. Examples in [Thermodynamics in the Sheet](thermodynamics.md#thermodynamics-in-the-sheet). To see them over the dome, use the Thermodynamics screen.

## Ideal gas

`ideal_gas('air', T=300, P=1)`: state of an ideal gas with variable cp, from two data. Examples, and when it is good enough, in [Ideal gas](thermodynamics.md#ideal-gas).

## Psychrometrics

`air`, `process`, `mix`, `supply`…: moist air states and balances of their processes. Examples in [Processes](psychrometrics.md#processes). To see them on the chart, use the Psychrometrics screen.

## Complex numbers

`pol`, `rect`, `par`, `power`, `roots`.

[Complex numbers](electricity.md#complex-numbers) · <span id="electricity"></span>[Electricity](electricity.md#electricity)

## Three-phase

`three_phase`.

[Three-phase](electricity.md#three-phase) · <span id="what-each-voltage-is"></span>[What each voltage is](electricity.md#what-each-voltage-is) · <span id="correcting-the-power-factor"></span>[Correcting the power factor](electricity.md#correcting-the-power-factor)

## Systems

`linear`, `solve`, `nsolve`, `gauss`, `det`, `inv`, `rank`, `eigen`.

[Systems](calculus.md#systems) · <span id="matrices"></span>[Matrices](calculus.md#matrices)

## Calculus

`diff`, `integrate`, `antiderivative`, `derivative`, `limit_at`, `integral`, `trapezoid`, `simpson`.

[Calculus](calculus.md#calculus)

## ODEs

`ode`, `rk4`, `rk4_sys`.

[ODEs](calculus.md#odes)

## Laplace

`laplace`, `inverse_laplace`.

[Laplace](calculus.md#laplace)

## Statistics

`normal`, `zq`, `tq`, `t_dist`, `chi2`, `f_dist`, `binomial`, `poisson`, `exponential`, `mean`, `stdev`, `describe`, `ci_mean`, `test_mean`, `anova`, `fit_linear`, `fit_poly`, `fit_exp`, `fit_power`, `fit`, `fit_plot`, `data_table`, `columns`.

[Statistics](statistics.md)

## Naval

`waterplane`, `sections_volume`, `waterlines_volume`, `hydrostatics`, `stability`, `gz_curve`, `gz_diagram`.

[Naval](naval.md) · <span id="gz-curve-at-large-angles"></span>[GZ curve at large angles](naval.md#gz-curve-at-large-angles)

## Sections

`rectangle`, `circle`, `tube`, `triangle`, `polygon`, `profile_I`, `profile_U`, `profile`.

[Sections](strength.md#sections) · <span id="the-first-moment-q"></span>[The first moment Q](strength.md#the-first-moment-q) · <span id="your-profiles"></span>[Your profiles](strength.md#your-profiles)

## Beams

`support`, `fixed`, `hinge`, `load`, `distributed`, `moment`.

[Beams](strength.md#beams)

## Stresses

.

[Stresses](strength.md#stresses) · <span id="in-a-beam"></span>[In a beam](strength.md#in-a-beam)

## Buckling

.

[Buckling](strength.md#buckling)

## Spanish names

Each function also has a Spanish name, and both always work. Functions that are not here have the same name in both languages.

| English | Spanish | English | Spanish |
|---|---|---|---|
| `water` | `agua` | `describe` | `describir` |
| `state` | `estado` | `ci_mean` | `ic_media` |
| `table` | `tabla` | `ci_proportion` | `ic_proporcion` |
| `diagram` | `diagrama` | `ci_variance` | `ic_varianza` |
| `air` | `aire` | `test_mean` | `contraste_media` |
| `mix` | `mezcla` | `test_proportion` | `contraste_proporcion` |
| `process` | `proceso` | `test_variance` | `contraste_varianza` |
| `coil` | `bateria` | `test_two_means` | `contraste_medias` |
| `humidify` | `humidificar` | `test_two_variances` | `contraste_varianzas` |
| `evaporative` | `evaporativo` | `fit_linear` | `ajuste_lineal` |
| `supply` | `impulsion` | `fit_poly` | `ajuste_pol` |
| `altitude` | `altitud` | `fit_exp` | `ajuste_exp` |
| `antiderivative` | `primitiva` | `fit_power` | `ajuste_pot` |
| `derivative` | `derivada` | `fit` | `ajuste` |
| `limit_at` | `limite` | `fit_plot` | `grafica_ajuste` |
| `trapezoid` | `trapecios` | `columns` | `columnas` |
| `data_table` | `tabla_datos` | `common` | `comun` |
| `ode` | `edo` | `waterplane` | `flotacion` |
| `midpoint` | `punto_medio` | `sections_volume` | `carena_cuadernas` |
| `euler_sys` | `euler_sis` | `waterlines_volume` | `carena_flotaciones` |
| `euler_imp_sys` | `euler_imp_sis` | `hydrostatics` | `hidrostaticas` |
| `rk4_sys` | `rk4_sis` | `stability` | `estabilidad` |
| `sweep` | `barrido` | `find_material` | `buscar_material` |
| `rank` | `rango` | `stress_strain` | `tension_deformacion` |
| `eigen` | `autovalores` | `reference` | `referencia` |
| `t_dist` | `t_student` | `element` | `elemento` |
| `f_dist` | `f_snedecor` | `ideal_gas` | `gas_ideal` |
| `gz_curve` | `curva_gz` | `gz_diagram` | `diagrama_gz` |
| `exponential` | `exponencial` | `three_phase` | `trifasica` |
| `inverse_laplace` | `laplace_inversa` | `compensate` | `compensar` |
| `section` | `seccion` | `rectangle` | `rectangulo` |
| `circle` | `circulo` | `tube` | `tubo` |
| `triangle` | `triangulo` | `polygon` | `poligono` |
| `profile` | `perfil` | `profile_I` | `perfil_I` |
| `profile_U` | `perfil_U` | `beam` | `viga` |
| `support` | `apoyo` | `fixed` | `empotrado` |
| `hinge` | `rotula` | `load` | `carga` |
| `distributed` | `repartida` | `moment` | `momento` |
| `buckling` | `pandeo` | | |

The relative humidity is `RH` in English and `HR` in Spanish, both as an input (`air(T=25, RH=50)`) and as a result (`a1.RH`).
