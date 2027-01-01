# Funciones de la Hoja

Todas las funciones de Sextant se usan escribiéndolas en una línea de la Hoja (o en `sextant calc "…"`). Aquí van por categorías, las mismas del menú `Ctrl+F`, que las escribe por ti.

## Unidades

`convert('kJ/kg', 'Btu/lb')` da el factor para multiplicar, como en EES, y `converttemp('C', 'F', 25)` pasa temperaturas. Ejemplos y lista de unidades en [Unidades](unidades.md#cambiar-de-unidad).

## Termodinámica

`estado`, `agua`, `sat`, `tabla` y `diagrama`: estados y saturación de cualquier fluido de CoolProp, tablas tipo Çengel y diagramas. Ejemplos en [Termodinámica en la Hoja](termodinamica.md#termodinámica-en-la-hoja). Para verlos sobre la campana, la pantalla de Termodinámica.

## Gas ideal

`gas_ideal('aire', T=300, P=1)`: estado de un gas ideal con cp variable, a partir de dos datos. Ejemplos, y cuándo vale, en [Gas ideal](termodinamica.md#gas-ideal).

## Psicrometría

`aire`, `proceso`, `mezcla`, `impulsion`…: estados del aire húmedo y balances de sus procesos. Ejemplos en [Procesos](psicrometria.md#procesos). Para verlos en la carta, la pantalla de Psicrometría.

## Complejos

`pol`, `rect`, `par`, `power`, `roots`.

[Complejos](electricidad.md#complejos) · <span id="electricidad"></span>[Electricidad](electricidad.md#electricidad)

## Trifásica

`trifasica`.

[Trifásica](electricidad.md#trifásica) · <span id="qué-es-cada-tensión"></span>[Qué es cada tensión](electricidad.md#qué-es-cada-tensión) · <span id="corregir-el-cos-φ"></span>[Corregir el cos φ](electricidad.md#corregir-el-cos-φ)

## Sistemas

`linear`, `solve`, `nsolve`, `gauss`, `det`, `inv`, `rango`, `autovalores`.

[Sistemas](calculo.md#sistemas) · <span id="matrices"></span>[Matrices](calculo.md#matrices)

## Cálculo

`diff`, `integrate`, `primitiva`, `derivada`, `limite`, `integral`, `trapecios`, `simpson`.

[Cálculo](calculo.md#cálculo)

## EDOs

`edo`, `rk4`, `rk4_sis`.

[EDOs](calculo.md#edos)

## Laplace

`laplace`, `laplace_inversa`.

[Laplace](calculo.md#laplace)

## Estadística

`normal`, `zq`, `tq`, `t_student`, `chi2`, `f_snedecor`, `binomial`, `poisson`, `exponencial`, `media`, `desviacion`, `describir`, `ic_media`, `contraste_media`, `anova`, `ajuste_lineal`, `ajuste_pol`, `ajuste_exp`, `ajuste_pot`, `ajuste`, `grafica_ajuste`, `tabla_datos`, `columnas`.

[Estadística](estadistica.md)

## Naval

`flotacion`, `carena_cuadernas`, `carena_flotaciones`, `hidrostaticas`, `estabilidad`, `curva_gz`, `diagrama_gz`.

[Naval](naval.md) · <span id="curva-gz-a-grandes-ángulos"></span>[Curva GZ a grandes ángulos](naval.md#curva-gz-a-grandes-ángulos)

## Secciones

`rectangulo`, `circulo`, `tubo`, `triangulo`, `poligono`, `perfil_I`, `perfil_U`, `perfil`.

[Secciones](resistencia.md#secciones) · <span id="el-momento-estático-q"></span>[El momento estático Q](resistencia.md#el-momento-estático-q) · <span id="tus-perfiles"></span>[Tus perfiles](resistencia.md#tus-perfiles)

## Vigas

`apoyo`, `empotrado`, `rotula`, `carga`, `repartida`, `momento`.

[Vigas](resistencia.md#vigas)

## Tensiones

.

[Tensiones](resistencia.md#tensiones) · <span id="en-una-viga"></span>[En una viga](resistencia.md#en-una-viga)

## Pandeo

.

[Pandeo](resistencia.md#pandeo)

## Nombres en inglés

Cada función tiene también un nombre en inglés, y los dos valen siempre. Las que no están aquí se llaman igual en los dos idiomas.

| Español | Inglés | Español | Inglés |
|---|---|---|---|
| `agua` | `water` | `describir` | `describe` |
| `estado` | `state` | `ic_media` | `ci_mean` |
| `tabla` | `table` | `ic_proporcion` | `ci_proportion` |
| `diagrama` | `diagram` | `ic_varianza` | `ci_variance` |
| `aire` | `air` | `contraste_media` | `test_mean` |
| `mezcla` | `mix` | `contraste_proporcion` | `test_proportion` |
| `proceso` | `process` | `contraste_varianza` | `test_variance` |
| `bateria` | `coil` | `contraste_medias` | `test_two_means` |
| `humidificar` | `humidify` | `contraste_varianzas` | `test_two_variances` |
| `evaporativo` | `evaporative` | `ajuste_lineal` | `fit_linear` |
| `impulsion` | `supply` | `ajuste_pol` | `fit_poly` |
| `altitud` | `altitude` | `ajuste_exp` | `fit_exp` |
| `primitiva` | `antiderivative` | `ajuste_pot` | `fit_power` |
| `derivada` | `derivative` | `ajuste` | `fit` |
| `limite` | `limit_at` | `grafica_ajuste` | `fit_plot` |
| `trapecios` | `trapezoid` | `columnas` | `columns` |
| `tabla_datos` | `data_table` | `comun` | `common` |
| `edo` | `ode` | `flotacion` | `waterplane` |
| `punto_medio` | `midpoint` | `carena_cuadernas` | `sections_volume` |
| `euler_sis` | `euler_sys` | `carena_flotaciones` | `waterlines_volume` |
| `euler_imp_sis` | `euler_imp_sys` | `hidrostaticas` | `hydrostatics` |
| `rk4_sis` | `rk4_sys` | `estabilidad` | `stability` |
| `barrido` | `sweep` | `buscar_material` | `find_material` |
| `rango` | `rank` | `tension_deformacion` | `stress_strain` |
| `autovalores` | `eigen` | `referencia` | `reference` |
| `t_student` | `t_dist` | `elemento` | `element` |
| `f_snedecor` | `f_dist` | `gas_ideal` | `ideal_gas` |
| `curva_gz` | `gz_curve` | `diagrama_gz` | `gz_diagram` |
| `exponencial` | `exponential` | `trifasica` | `three_phase` |
| `laplace_inversa` | `inverse_laplace` | `compensar` | `compensate` |
| `seccion` | `section` | `rectangulo` | `rectangle` |
| `circulo` | `circle` | `tubo` | `tube` |
| `triangulo` | `triangle` | `poligono` | `polygon` |
| `perfil` | `profile` | `perfil_I` | `profile_I` |
| `perfil_U` | `profile_U` | `viga` | `beam` |
| `apoyo` | `support` | `empotrado` | `fixed` |
| `rotula` | `hinge` | `carga` | `load` |
| `repartida` | `distributed` | `momento` | `moment` |
| `pandeo` | `buckling` | | |

La humedad relativa es `HR` en español y `RH` en inglés, tanto en los datos (`aire(T=25, HR=50)`) como en el resultado (`a1.HR`).
