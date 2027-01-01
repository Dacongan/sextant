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

| Type | Result |
|---|---|
| `pol(3+4j)` | `(5, 53.13)`: magnitude and angle in degrees |
| `rect(10, -30)` | `8.6603 - 5j  =  10.000 ∠ -30.00°` |
| `par(10, 5j, -8j)` | `6.4 + 4.8j  =  8.0000 ∠ 36.87°` (impedances in parallel) |
| `power(230, 5-2j)` | `1150 + 460j  =  1238.6 ∠ 21.80°` (S = V·I*, rms phasors) |
| `roots(-8, 3)` | the 3 cube roots of −8 |

- `conj` (conjugate), `re` and `im` (real and imaginary part).
- The angles of `pol` and `rect` are in **degrees**.
- `pol`, `rect`, `par`, `power` and `roots` accept values with units: `rect(230 [V], 30)` gives the phasor in V, `pol(Z)` gives the magnitude in Ω and `power(U, I)` gives S in VA. The angle given by `pol` is a number in degrees.
- In `rect`, an angle without a unit is in degrees; with a unit, it is converted: `rect(230 [V], 30 [deg])` and `rect(230 [V], 0.5236 [rad])` give 230 ∠ 30°. `atan` returns radians without a unit, so inside `rect` it takes `[deg]` after it: `rect(S, atan(Q/P) [deg])`.

### Electricity

Electrical units go in brackets like the rest, and complex numbers can have units:

```
U = rect(230, 30) [V]          → (199.19 + 115j  =  230.00 ∠ 30.00°) V
Z = (3 + 4j) [ohm]             → (3 + 4j  =  5.0000 ∠ 53.13°) Ω
I = U/Z                        → (42.302 - 18.07j  =  46.000 ∠ -23.13°) A
S = U*conj(I)                  → (6.348 + 8.464j  =  10.580 ∠ 53.13°) kVA
S = power(U, I)                → (6.348 + 8.464j  =  10.580 ∠ 53.13°) kVA
pol(Z)                         → (5 Ω, 53.13)
P = re(S) [kW]                 → 6.348 kW
Q = im(S) [kVAr]               → 8.464 kVAr
f = 50 [Hz]
C = 100 [uF]                   → 100 µF
Xc = 1/(2*pi*f*C)              → 31.831 Ω
L = 10 [mH]
XL = 2*pi*f*L                  → 3.1416 Ω
```

- **Units:** `[V] [kV] [A] [mA] [ohm] [Ω] [kΩ] [S] [mS] [F] [mF] [uF] [µF] [nF] [pF] [H] [mH] [C]`… and for power `[W] [kW] [VA] [kVA] [VAr] [kVAr]` (also `[var]`, `[kvar]`). `[C]` alone is °C; the coulomb is written `[A·s]` or `[coulomb]`.
- **Simplification:** a result that mixes electrical units comes out in its named unit and with a prefix: `V/Ω` → A, `Hz·mH` → Ω, `1/Ω` → S, `V·A` → kVA. Only its appearance changes. If you set the unit yourself (`I [mA]`), it is respected.
- **W, VA and VAr** are the same quantity for Pint: it does not warn if you add P and Q. `U*conj(I)` comes out in VA; the real and imaginary parts are converted to W and VAr with a bracket at the end, as above.
- **Mind the bracket at the end:** `q = C*230 [V]` asks to convert `C*230` to volts (an error). Write `q = C*(230 [V])` or define `U = 230 [V]` first.

## Three-phase

`three_phase` solves a star or delta load, balanced or not, with its three phases. It gives the voltages, currents and powers as phasors, and the steps to reach them.

| Type | What it is |
|---|---|
| `three_phase(400 [V], 8+6j [ohm])` | balanced star, with no neutral |
| `three_phase(400 [V], [Z_R, Z_S, Z_T])` | unbalanced star, with no neutral |
| `three_phase(400 [V], [Z_R, Z_S, Z_T], neutral=0 [ohm])` | with an ideal neutral, or with its impedance: `neutral=0.5 [ohm]` |
| `three_phase(400 [V], [Z_RS, Z_ST, Z_TR], load='delta')` | in delta |
| `three_phase(400 [V], Z, line=0.2+0.4j [ohm])` | with the impedance of each line conductor |
| `three_phase(230 [V], Z, voltage='phase')` | the given voltage is the phase voltage |
| `three_phase(400 [V], Z, sequence='inverse', origin='RS')` | TSR sequence, with U_RS at 0° |

Unless told otherwise, the voltage is the line voltage, the sequence is direct (RST) and **U_ST is at 0°**. The result always starts with what it has assumed. `'positive'` and `'negative'` also work for the sequence. Impedances with no unit are in ohms, and inside a call `8+6j [ohm]` is a single value.

```
Z_R = 10 [ohm]
Z_S = 8 + 6j [ohm]
Z_T = 5 - 5j [ohm]
c = three_phase(400 [V], [Z_R, Z_S, Z_T])    → S = 18.417 kVA · cos φ = 0.999 (c)
c.IR                                         → 33.541 ∠ 87.83° A
c.UNN                                        → 104.99 ∠ 83.06° V
```

### What each voltage is

One rule: **U_XY = V_X − V_Y**. Letters with no prime are on the network side, and those with a prime, on the load side:

```
N ── U_RN ── R ── Z_L ── R' ── Z_R ── N'
```

In the Sheet, the prime is written as a `p`.

| In the Sheet | Is |
|---|---|
| `c.URN`, `c.USN`, `c.UTN` | phase voltages of the network |
| `c.URS`, `c.UST`, `c.UTR` | line voltages of the network |
| `c.URNp`, `c.USNp`, `c.UTNp` | U_R'N', U_S'N' and U_T'N': the voltage across each impedance of the star |
| `c.URSp`, `c.USTp`, `c.UTRp` | U_R'S', U_S'T' and U_T'R': line voltages at the load |
| `c.UNN` | **U_NN' = V_N − V_N'**: the network neutral with respect to the load neutral |
| `c.IR`, `c.IS`, `c.IT`, `c.IN` | line currents, from the network to the load, and the neutral current, on its way back |
| `c.IRS`, `c.IST`, `c.ITR` | delta currents; I_RS goes from R to S, and I_R = I_RS − I_TR |
| `c.SR`… or `c.SRS`… | power of each impedance, S = U·I* |
| `c.S`, `c.P`, `c.Q`, `c.pf` | totals of the load |
| `c.Sg`, `c.Pg`, `c.Qg` | what the network gives: the load, the line and the neutral |

- **The load neutral with respect to the network's is U_N'N, with the opposite sign.** In the example, U_NN' = 104.99 ∠ 83.06° V and U_N'N = 104.99 ∠ −96.94° V. The screen shows both. In each phase, U_R'N' = U_RN + U_NN' if the line is ideal.
- Some textbooks put the prime on the generator's neutral and not on the load's. Before comparing, check which one has it.
- Values are RMS. Q is positive if the load is inductive, and cos φ carries (i) if it is lagging or (c) if it is leading.
- **Two loads in parallel**, with an ideal line: one call for each and the phasors are added, `c1.IR + c2.IR` and `c1.S + c2.S`. With a line impedance this does not work, because each load changes the voltage of the other.
- The three phases are always solved with the same solver as the [circuits](circuits.md#solving), which checks the solution and the power balance. There is an example circuit already drawn, [`three_phase.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/en/three_phase.sxc).
- LaTeX gets the steps and a table with each phase.

### Correcting the power factor

`compensate` gives the three equal capacitors that take the load to the power factor you ask for, in delta and in star:

```
M = three_phase(400 [V], 24+18j [ohm], load='delta', line=0.2+0.4j [ohm])
b = compensate(M, 0.95, 50 [Hz])             → C_Δ = 35.762 µF · C_λ = 107.29 µF · cos φ = 0.95 (i)
b = compensate(20 [kW], 0.95, 50 [Hz], voltage=400 [V], from_pf=0.7)
```

- It starts from a load already calculated, or from its active power, its line voltage and its present (lagging) power factor.
- Then **the circuit is solved again with the capacitors connected**, next to the load. The power factor shown is the one of that solution: `b.before` and `b.after` are the two circuits, with everything in the table above. `b.CD` and `b.CY` are the capacitances of each capacitor, and `b.Qc`, the reactive power of the three.
- The power factor you ask for is lagging. With `nature='c'`, leading.
- It warns if the installation becomes leading and if the load is unbalanced: three equal capacitors correct the overall power factor, not that of each phase.
- If the load is unbalanced and the line is not ideal, the capacitors change the voltage of each phase. Then the power factor does not end up exactly where asked, and it says so.

## Systems

| Type | Result |
|---|---|
| `linear([[2,1],[1,-1]], [3,0])` | `[1, 1]` (system A·x = b; accepts complex numbers) |
| `solve([x+y-3, x-y-1], [x, y])` | `{x: 2, y: 1}` |
| `nsolve(cos(x)-x, x, 1)` | numerical solution starting from x = 1 |

### Matrices

Matrices are written as in MATLAB: `;` separates rows and a space or a comma separates elements.

| Type | Result |
|---|---|
| `A = [2 1 -1; -3 -1 2; -2 1 2]` | 3×3 matrix, with exact fractions |
| `gauss(A, [8; -11; -3])` | `x = (2, 3, -1)`: row operations step by step to the reduced row echelon form, ranks (Rouché-Capelli) and comparison with NumPy |
| `gauss(A)` | only the reduced row echelon form |
| `det(A)`, `inv(A)`, `rank(A)` | determinant, inverse and rank |
| `eigen([2 1; 1 2])` | table of eigenvalues, multiplicity and eigenvectors |
| `A*B`, `A.T`, `A[0, 1]` | matrix product, transpose and element (indices start at 0) |

- `[1 -2]` is two elements and `[1 - 2]` is one, as in MATLAB. A bracket with only commas (`[1, 2, 3]`) is still a list.
- The unit goes after the matrix and is the same for all elements: `F = [10; 20] [kN]` or `F [kN] = [10; 20]`. With `K = [2 1; 1 3] [kN/m]`, `K**-1*F` comes out in m, `F [N]` changes the unit and `F[0]` is 10 kN. After a list (`[1, 2] [m]`), the unit is given to each element.
- With `F = [10; 20] [kN]` and that `K`, `linear(K, F)` and `gauss(K, F)` give x in m, `inv(K)` comes out in m/kN, `det(K)` in kN²/m² and `eigen(K)` in kN/m. The steps of `gauss` use only the numbers; below the matrix it says which unit each thing is in.
- `K.inv()`, `K.det()`, `K.pinv()`, `K.adjugate()`, `K.norm()`, `K.row(0)`, `K.col(0)` and `K.H` also keep the unit. The other SymPy methods (`K.eigenvals()`, `K.cofactor(0, 0)`, `K.applyfunc(...)`, `K.LUdecomposition()`…) give only the numbers; for eigenvalues, use `eigen(K)`. Matrices of temperatures go in K, not in °C.
- If the system is underdetermined, `gauss` gives the general solution with parameters t₁, t₂…; if it is inconsistent, it says so.

## Calculus

| Type | Result |
|---|---|
| `diff(sin(x)*x, x)` | `x⋅cos(x) + sin(x)` |
| `integrate(x^2*exp(-x), (x, 0, oo))` | `2` |
| `antiderivative(1/x)` | `log(x)` |
| `derivative(x^3, n=2)` | `6⋅x` |
| `limit_at(sin(x)/x, 0)` | `1` (`side="+"` or `"-"` for one-sided limits) |
| `integral(exp(-x), 0, inf)` | `1` (if there is no antiderivative, it uses `quad` and tells you) |
| `trapezoid(x^2, 0, 1, n=4)` | the table xᵢ, f(xᵢ), multiplier and product, compared with `quad` |
| `simpson([1, 2, 3], h=0.5)` | Simpson 1/3 with tabulated values (`simpson38` for 3/8) |

`inf` works as an integration limit, the same as `oo`.

## ODEs

| Type | Result |
|---|---|
| `ode("y'' + 4*y = 0", "y(0)=1, y'(0)=0")` | `y(x) = cos(2⋅x)` |
| `rk4(x + y, 0, 1, 0.1, 0.5)` | y' = x + y with y(0) = 1, step 0.1 up to x = 0.5: table with k₁…k₄ and error |
| `rk4_sys("y' = z, z' = -4*y", 0, [1, 0], 0.1, 1)` | system of ODEs: table with the k of each unknown at each step |
| `rk4_sys("y'' + 4*y = 0", 0, [1, 0], 0.1, 1)` | turns it into a system (y1 = y, y2 = y') and solves it the same way |

The ODE methods all have the same form, `method(f, x0, y0, h, xf)`: `euler` (or `euler_exp`), `euler_imp`, `heun`, `rk2` (or `midpoint`) and `rk4`. For systems, `method("equations", x0, [y0, …], h, xf)`: `euler_sys`, `euler_imp_sys` and `rk4_sys`. The equations go in quotes, separated by commas; the exact solution is only looked for if the system is linear with constant coefficients.

## Laplace

| Type | Result |
|---|---|
| `F = laplace(exp(-2*t)*sin(3*t))` | `F(s) = 3/(s² + 4·s + 13)`, with the property applied to each term and where it converges |
| `f = inverse_laplace((s + 3)/((s + 1)*(s + 2)^2))` | `f(t) = -t·exp(-2·t) + 2·exp(-t) - 2·exp(-2·t)`, with its partial fractions |
| `laplace("(t - 1)*u(t - 1) + 3*delta(t)")` | in quotes, the step `u` and the impulse `delta` also work |
| `laplace("exp(-a*t)*cos(w*t)")` | in quotes, parameters with a letter also work; they are assumed to be positive |
| `inverse_laplace("exp(-2*s)/(s^2 + 1)")` | with a delay: `sin(t - 2)·u(t - 2)` |

- `F.F` and `f.f` are the function, to keep working with it: `inverse_laplace(F.F/s)`, `plot(f.f, (t, 0, 5))`.
- The function is of `t`, and its transform, of `s`. They take no units.
- The inverse takes quotients of polynomials, also with delays. Before showing it, Sextant checks that its transform gives F(s) back.
- If the denominator has no exact roots, they are found with decimals.
- The steps are also exported to LaTeX.

## Statistics

Distributions (normal, t, χ² and F and their inverses; binomial, Poisson and exponential), descriptive statistics, confidence intervals, hypothesis tests and least-squares fits. Intervals and tests accept the data or only its summary (mean, s, n).

| Type | Result |
|---|---|
| `normal(1.96)` | `P(Z ≤ 1.96) = 0.975`, the right tail, two tails and the density (`mu=`, `sigma=` for another normal) |
| `zq(0.975)`, `tq(0.975, 10)` | `1.96`, `2.2281`: the value with P(X ≤ q) = p (also `chi2q` and `fq`) |
| `t_dist(2, 5)`, `chi2(3, 4)`, `f_dist(2, 3, 4)` | probabilities of t, χ² and F |
| `binomial(2, 5, 0.3)` | `P(X = 2) = 0.3087`, P(X ≤ 2) term by term, the tails, the mean and the variance (k, n, p) |
| `poisson(3, 2.5)` | the same with a Poisson of mean 2.5 |
| `exponential(1.5, 2)` | P(X > 1.5), P(X ≤ 1.5) and the density with rate λ = 2 (mean 0.5) |
| `mean(R)`, `stdev(R)` | the mean and the sample standard deviation (n − 1) of a column, with its unit and its ± |
| `describe([4.1, 3.9, 4.3, 4.0])` | n, mean, s, s², standard error, quartiles, minimum and maximum |
| `ci_mean(data)` or `ci_mean(mean=4.1, s=0.2, n=10)` | confidence interval of the mean (z if you give `sigma=`, otherwise t); also `ci_proportion` and `ci_variance` |
| `test_mean(data, mu0=4, alt='>')` | statistic, p-value, critical region and whether H₀ is rejected (`alpha=0.05`) |
| `test_proportion`, `test_variance`, `test_two_means`, `test_two_variances` | the other tests (`equal_var=False` for Welch) |
| `anova([5.1, 4.9, 5.3], [5.6, 5.8, 5.5], [5.0, 5.2, 4.8])` | one-way ANOVA: means, sums of squares, F, p-value and whether the hypothesis that all the means are equal is rejected (`alpha=0.05`) |
| `fit_linear([1 2.1; 2 3.9; 3 6.2; 4 7.8])` | `y = 1.94*x + 0.15`, m and b ± standard error, intervals, r and r² |
| `fit_poly(x, y, degree=2)` | least-squares polynomial |
| `fit_exp(x, y)`, `fit_power(x, y)` | y = a·e^(b·x) and y = a·x^b, linearizing ln y |
| `fit('a*exp(-b*x) + c', x, y, p0=[4, 1, 1])` | any model, with `curve_fit` |
| `fit_linear(I, V, weighted=True)` | weights with 1/u², with the uncertainty of each y reading (works in every fit) |
| `f.m`, `f.se_m` | the slope of `f = fit_linear(I, V)` and its standard error, with their unit (`f.b`, `f.a0`…) |
| `fit_plot(f, file='fit.pdf')` | points with their bars and curve of the fit; `Ctrl+G` opens it in the viewer |
| `data_table(V, I, R)` | the table of the data, with units and ± (`digits=2` to show 2 digits) |
| `d = columns('data.csv')` | reads the columns of a CSV: `d.t`, `d.T`… from the header, or `d.c0`, `d.c1`… |

- Data go as a list (`[1, 2, 3]`), a row (`[1 2 3]`) or a column (`[1; 2; 3]`). In the fits you can paste a two-column matrix, x and y.
- **Columns with a unit** (`[1.02, 2.05] [V]`) work in the fits, and each parameter comes out with its own. See [Columns of data](sheet.md#columns-of-data).
- **The standard error comes from the scatter** of the points around the curve, also when weighting. What comes from propagating the ± of the data is something else, and goes apart, in the column “± from the bars”.
- **The ± of `f.m` is the larger of the two**, and a warning says which one and how much the other is. They are not added, because the scatter already includes the error of each reading. If the scatter wins, it counts as one more input, “f (scatter)”, in everything you calculate afterwards, and it moves all the parameters of the fit together: in `f.m*x + f.b` their errors compensate as they should. If the data have no ±, `f.m` carries the standard error.
- **With as many points as parameters** (a line with two) there is no standard error: `f.m` carries the one from the bars. Without ±, that fit gives an error.
- **Without `weighted=True`, the error bars do not change the fit.** Weighting uses only the uncertainty of each y reading: not that of x, nor `common(...)`. The result always says which one was used. With weights, s is replaced by χ²/ν, which should be close to 1 if the uncertainties are realistic.
- `alt` is `'two-sided' (or `'≠'`), `'<'` or `'>'`; `conf=0.99` changes the confidence level.
- `anova` assumes normal, independent data with the same variance in every group: Sextant does not check it.
- The steps of `binomial`, `poisson`, `exponential` and `anova` are also exported to LaTeX.
- `columns` accepts `,`, `;` or tab as separator; with `;` or tab, also the decimal comma.
- If a column has missing cells in the middle, it says which rows they are and shows "—" in their place, so that each value stays in its row. Row-by-row calculations keep the gap there, and `mean` or `stdev` say which rows are missing instead of giving a partial number. The fits and their plots use only the complete rows, and say how many are left out. A column may be shorter at the end.

## Naval

Hydrostatics from tabulated data, as in ship theory: waterplane, displaced volume by stations or by waterlines, and full hydrostatics from the table of offsets. Each result comes with the table of multipliers, products and sums of the chosen rule (Simpson 1/3, Simpson 3/8 or trapezoidal). The table of offsets is pasted as a matrix: `[0 0.9 1.2; 0 2.4 3.0; …]`.

```
"Table of offsets: rows = stations (from stern to bow), columns = waterlines (from the keel)"
Y = [0 0.9 1.2; 0 2.4 3.0; 0 3.0 3.6; 0 2.6 3.2; 0 1.0 1.4]
r = hydrostatics(Y, hx=10 [m], hz=1 [m])      ∇ = 324.89 m³, Δ = 333.01 t, KB = 1.2367 m, KM_T = 3.5407 m  (Simpson 1/3)
r.kb                                          1.2367 m
```

| Type | Result |
|---|---|
| `waterplane([0 3 4 3 0], 10 [m])` | waterplane area A_F, center of flotation XF and moments of inertia I_T and I_L, with the Simpson table |
| `sections_volume([0 8 12 9 0], 10 [m])` | displaced volume ∇ and LCB from the station areas (sectional area curve) |
| `waterlines_volume([0 186 231], 1 [m])` | displaced volume ∇, KB and draft from the waterplane areas |
| `hydrostatics(Y, hx=10 [m], hz=1 [m])` | all of the above from the table of offsets, plus Δ, BM, KM and TPC (`rho=1.025` in t/m³) |
| `stability(r, kg=4.6 [m], heel=5)` | initial stability with the hydrostatics `r`: GM, GZ arm and righting moment for that heel in degrees (+ to starboard) |
| `gz_curve(Y, hx=8 [m], hz=1.5 [m], T=6 [m], kg=6.2 [m])` | GZ curve from 0° to 90°: maximum GZ, angle of vanishing stability, areas under the curve and IMO criteria |
| `gz_diagram(G, file='gz.pdf')` | plot of the curve `G`, which can be exported to PDF, SVG or PNG |

- `rule='simpson'` (Simpson 1/3, the default), `rule='3/8'` or `rule='trapezoid'`. If the number of intervals does not suit the rule, the error says at which station or waterline it fails.
- `stability` uses GZ = GM·sin φ, which is only valid for small angles of heel: above 10° a warning appears. For large angles there is [`gz_curve`](#gz-curve-at-large-angles).
- `sextant naval` opens all this on a screen of its own, with the [3D hull](interface.md#naval-engineering).
- x is measured from the aft perpendicular (the first station is at `x0`, 0 by default) and z from the keel (`z0`). Midship is the center of the stations and distances to it are positive toward the bow.
- Half-breadths and areas go in m and m²; the steps accept units (`10 [m]`, `200 [cm]`) or a number in meters.

### GZ curve at large angles

```
G = gz_curve(Y, hx=8 [m], hz=1.5 [m], T=6 [m], kg=6.2 [m])
G.gz_max                                      0.51871 m
G.vanish                                      56.987 deg
gz_diagram(G)                                 ▸ 2D plot
```

The table of offsets `Y` must go **up to the deck**, with rows for the stations and columns for the waterlines from the keel. The draft `T` is given separately and can be any value below the last waterline. The sheet [`stability.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/stability.sx) has the complete example.

For each heel, it finds the inclined waterline that keeps the displacement constant, and GZ = y_B·cos φ + (z_B − KG)·sin φ. The result has `gm`, `gz_max`, `heel_max` (heel at the maximum), `vanish` (angle of vanishing stability), `loll` (angle of loll if GM < 0), `deck` (heel at which the deck gets wet), `area30`, `area40`, `area30_40` and `area_total` (up to the vanishing angle).

- **The last waterline of the table is taken as the deck**, watertight and without sheer. The result says at what heel it gets wet: from there on, the curve only holds if it really is the deck. Superstructures do not count.
- The ship does not change trim as it heels.
- Between waterlines, the side follows a smooth curve through every point of the table. That is why the volume and GM can differ slightly from those of `hydrostatics`, which also integrates vertically with the chosen rule.
- The criteria are the general ones of the [IMO 2008 IS Code, resolution MSC.267(85), part A, 2.2](<https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.267(85).pdf>). **Sextant does not know the down-flooding angle**: if it is below 40°, the areas from 0° to 40° and from 30° to 40° only count up to it, and a criterion that passes here may not pass. The weather criterion is not included either. KG must already include the free surface correction. This is an indicative check: it does not replace the ship's stability booklet.

## Sections

`section` works out the cross-section of a beam from its pieces. It gives the area, the centroid, the second moments of area, the section moduli and the radii of gyration, draws it with its axes and shows the Steiner table.

```
s = section(rectangle(12 [cm], 1 [cm]), rectangle(0.5 [cm], 19 [cm]))

section of 2 pieces · A = 21.5 cm² · I_z = 817.02 cm⁴
A    21.5 cm²                      y
y_c  4.9186 cm from the top        │
I_z  817.02 cm⁴             ⠛⠛⠛⠛⠛⠛⢻⡟⠛⠛⠛⠛⠛⠛
I_y  144.2 cm⁴                    ⢸⡇
W₁   166.11 cm³ (top)     ────────⢸●──────── z
W₂   54.174 cm³ (bottom)          ⢸⡇
…
piece                         A [cm²]  y [cm]  own I [cm⁴]  d_y [cm]  A·d_y² [cm⁴]
1      rectangle 12 × 1 cm         12     0.5            1   -4.4186        234.29
2      rectangle 0.5 × 19 cm      9.5    10.5       285.79    5.5814        295.94
Σ                                21.5               286.79                  530.23
y_c = ΣA·y / ΣA = 105.75 / 21.5 = 4.9186 cm
I_z = Σ(own I + A·d_y²) = 286.79 + 530.23 = 817.02 cm⁴
```

| Type | Piece |
|---|---|
| `rectangle(12 [cm], 1 [cm])` | width and height |
| `circle(10 [cm])` · `tube(10 [cm], 5 [mm])` | diameter · outer diameter and wall |
| `triangle(6 [cm], 9 [cm])` | isosceles, with the base at the bottom |
| `polygon([0 0; 5 0; 0 8] [cm])` | its corners in order, one per row: x to the right and y downwards |
| `profile_I(300 [mm], 150 [mm], 7.1 [mm], 10.7 [mm], 15 [mm])` | I profile: depth h, width b, web tw, flanges tf and fillet radius r (0 without it) |
| `profile_U(180 [mm], 70 [mm], 8 [mm], 11 [mm], 11 [mm])` | channel placed like the letter U, flanges upwards: h is the length of the web and b that of the flanges |
| `profile('IPE 300')` | a profile from [your CSV](#your-profiles) |

**Where each piece goes.** They are centred and go from top to bottom: each one rises until it touches what is above it. So a UPN with its flanges downwards rests on the IPN on its web, not on the tips of its flanges:

```
c = section(profile_U(180 [mm], 70 [mm], 8 [mm], 11 [mm], 11 [mm], rotation=180), profile_I(300 [mm], 125 [mm], 10.8 [mm], 16.2 [mm]))
```

- `x=` and `y=` put the **centroid** of the piece where you want: x from the central axis, positive to the right, and y from the top.
- `rotation=` turns it in degrees, counterclockwise.
- `hole=True` takes material away. A hole needs its `y`: `rectangle(16 [cm], 26 [cm], y=15 [cm], hole=True)`.
- If two pieces overlap or a hole goes outside the material, it gives an error and says at what height.

**What it gives.** `s.A`, `s.yc`, `s.xc`, `s.h`, `s.Iz`, `s.Iy`, `s.Izy`, `s.W1`, `s.W2`, `s.iz`, `s.iy`, `s.I1`, `s.I2` and `s.theta`.

- **y_c is measured from the top.** I_z is the second moment about the horizontal axis through the centroid, and I_y, about the vertical one.
- W₁ = I_z/y_c is that of the top fibre, and W₂ that of the bottom one.
- The sign of I_zy is with z to the right and y upwards. θ goes from the z axis to the axis of I₁, the larger second moment, counterclockwise. If I_zy is not 0, it warns you: σ = M·y/I_z does not hold as it is.
- The numbers come in the unit of the first piece, with a power of 10 if they are very large: `140.15·10⁶ mm⁴`.

### The first moment Q

`s.Q(y)` gives the first moment of the part **above** that height, measured from the top, and the width b at that fibre. With no height, at the neutral axis, where it is largest.

```
V = 10 [kN]
q = s.Q()                          Q = 56.862 cm³ · b = 0.5 cm
tau = V*q.Q/(s.Iz*q.b) [MPa]       13.919 MPa
flange = s.Q(1 [cm])               Q = 53.023 cm³ · b = 12 cm just above and 0.5 cm just below
V*flange.Q/(s.Iz*flange.b) [MPa]   [0.54082 MPa, 12.98 MPa]
```

Where the width changes suddenly, `b` holds both, the one above and the one below, and the stress comes out twice too. Separately they are `flange.b1` and `flange.b2`. `q.A` is the area of the part above and `q.y` the distance from its centroid to the neutral axis.

### Your profiles

Sextant does not come with tables of profiles: it works out each one from its sizes and its fillet radii. If you always use the same ones, write them in a CSV of your own, `profiles.csv`, in the `.config/sextant` folder of your user. It stays on your computer. The sizes go in mm and the type is `I` (also for HE) or `U`:

```
name,type,h,b,tw,tf,r
IPE 300,I,300,150,7.1,10.7,15
```

- `profile('IPE 300')` or `profile('ipe300')`, either works. `;` as separator and the decimal comma are fine.
- Another file: `profile('IPE 300', file='my_profiles.csv')`. A sheet with `profile` needs that CSV: if you share it, send the file too or write the sizes.

**Careful with IPN and UPN: their flanges are tapered.** `profile_I` and `profile_U` have flanges of constant thickness, like IPE and HE. Those of IPN and UPN get thinner towards the tip, and with their nominal sizes the result comes out **above the real one**. In IPN 300 and UPN 180, 200 and 300, against the Ensidesa handbook: the area, 2 %; I_z, 3 %; and **I_y, between 15 and 18 %**. To check a member about its weak axis, or its buckling, use the I_y from the manufacturer's table. Sextant warns about it with ⚠ on the line: always for profiles called IPN or UPN, and also when it cannot tell, that is, for `profile_I` and `profile_U` with a fillet radius and for profiles in your CSV with another name. For IPE, HE, HL, HD, HP and UPE, and those without a radius, there is no warning.

In LaTeX (`Ctrl+L`), a section comes out drawn to scale with TikZ, with its dimensions, the Steiner table and the calculations. The preamble then also needs `tikz`. The sheet [`plate_girder.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/plate_girder.sx) checks a beam made of three plates.

## Beams

`beam` solves a straight beam with its constraints and loads, also if it is statically indeterminate. It gives the reactions and N, V and M in each stretch. With the [section](#sections) it also gives σ, τ and the shear flow, and with E, the slopes and the deflection.

```
v = beam(8 [m], fixed(0 [m]), support(8 [m]), distributed(5 [kN/m]), load(20 [kN], 4 [m]))

8 m beam, statically indeterminate to degree 1 · max M = −70 kN·m at A
R_A      38.75 kN  upwards
M_A      −70 kN·m  tension at the top; the fixed end exerts a counterclockwise moment
R_B      21.25 kN  upwards
max M +  45 kN·m   at x = 4 m, tension at the bottom
max M −  −70 kN·m  at A, tension at the top
max V    38.75 kN  at A
…
3. Compatibility: with the constraints in place, those points do not move
   deflection at B: 3626.7 − 170.67·R_B = 0  → R_B = 21.25 kN
```

The length goes first and then the constraints and the loads, in any order. x is measured from the left end.

| Write | What it is |
|---|---|
| `support(8 [m])` | support. The first is pinned and the others, rollers; if there is a fixed end, all are rollers. `pinned=True` changes it |
| `fixed(0 [m])` | fixed end |
| `hinge(4 [m])` | internal hinge: M is 0 there |
| `load(20 [kN], 4 [m])` | downward force. With `angle=30`, tilted 30° from the vertical: it pushes down and to the right |
| `distributed(5 [kN/m])` · `distributed(5 [kN/m], 2 [m], 6 [m])` | downward distributed load, along the whole beam or from one point to another |
| `distributed(0 [kN/m], 0 [m], 6 [m], 12 [kN/m])` | triangular or trapezoidal: from the first value to the last |
| `moment(12 [kN*m], 3 [m])` | applied moment, clockwise |

The supports are called A, B, C… from left to right. A negative load acts the other way.

**What it gives.** `v.RA`, `v.HA` and `v.MA` (and those of the other supports); `v.Mmax` and `v.xMmax`, and the same for V and N; `v.M(3 [m])`, `v.V(3 [m])` and `v.N(3 [m])` at any point. Where the value jumps you get both, the one on the left and the one on the right.

- With `section=s`: `v.sigma` and `v.tau`, the largest values; `v.sigma_t` and `v.sigma_c`, the largest tension and compression, and `v.f`, the shear flow at the joint between pieces. Also `v.sigma_vm`, the largest Von Mises stress, shown in the table as “max σ_VM” with its point, and [`v.mohr(x, y)`](#in-a-beam), the state at a point.
- With `E=210 [GPa]`: `v.deflection` and `v.xdeflection`, `v.v(3 [m])` and `v.slope(0 [m])`, in radians.
- With `sigma_e=275 [MPa]`: `v.eta`, the safety against yield, and `v.W`, the section modulus needed. With `gamma_M=1.05` it also says whether it passes.

**Signs**

- V is positive if the force points up on the left face of the cut. M is positive if it puts the bottom fibre in tension, and N, if it is tension.
- `v.MA` is the bending moment at the fixed end, with its sign.
- v is positive upwards and the slope, counterclockwise: EI·v″ = M. So the deflection of a loaded beam comes out negative. The table always says it in words: “1.9774 mm downwards”.

**The steps.** First equilibrium, then the internal forces, and then the stresses, the slopes and the deflection. If the beam is statically indeterminate, the redundant constraints are removed, the movement of each point under each load is worked out (superposition) and compatibility is imposed. The degree also counts the horizontal constraints: a beam fixed at both ends is of degree 3, one of them horizontal.

<img src="screenshots/beam.svg" alt="V, M and deflected-shape diagrams of the beam of beams.sx in the viewer" width="100%">

**The diagrams.** `plot(v)` draws V, M and, if there are any, N and the deflected shape, one below the other and with the values at the important points. **A positive bending moment is drawn downwards**, on the side of the fibre in tension. `plot(v, file='beam.pdf')` exports them.

**With unknowns.** A load, a distance or a dimension of the section can be unknown, and `Ctrl+R` finds it:

```
s = section(rectangle(b, 2*b))
v = beam(6 [m], support(0 [m]), support(6 [m]), load(20 [kN], 3 [m]), section=s)
v.sigma = 10 [MPa]
b ~ 150 [mm]                       b = 165.1 mm
```

**In LaTeX** (`Ctrl+L`) you get the drawing of the beam, the values and the steps. If you have the macro package `resistencia_macros.sty`, next to the `.tex` or installed, the beam is drawn with its symbols, with the diagrams below it using `\ley`. LaTeX decides when it compiles: without it, the beam is drawn with TikZ.

**What it does not calculate**: shear deflection, buckling (for a compressed bar, [`buckling`](#buckling)), torsion, elastic supports or settlements. The section and E are the same along the whole beam. If a constraint is missing or the beam is a mechanism, it says so and gives no numbers.

The sheet [`beams.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/beams.sx) solves a statically indeterminate beam and the same one with a hinge.

## Stresses

`mohr` studies a point in plane stress. It gives the principal stresses and their direction, the maximum τ, Von Mises and Tresca, with the steps. It draws Mohr's circle and, beside it, the element as given and turned.

```
m = mohr(80 [MPa], -20 [MPa], 30 [MPa], sigma_e=275 [MPa], gamma_M=1.05)

σ₁              88.31 MPa   at 15.48° from the x axis
σ₂              −28.31 MPa  at −74.52° from the x axis
in-plane max τ  58.31 MPa   at −29.52° and 60.48° from the x axis
absolute max τ  58.31 MPa   the same
σ_VM            105.36 MPa  Von Mises
σ_Tresca        116.62 MPa  Tresca: 2·absolute max τ
η_VM            2.6102      σ_e = 275 MPa and γ_M = 1.05: met
…
```

The data are σ_x, σ_y and τ_xy. Those left out are 0: `mohr(125 [MPa])` is simple tension.

**What it gives.** `m.sigma1`, `m.sigma2`, `m.theta`, `m.tau_plane`, `m.tau_max`, `m.sigma_vm` and `m.sigma_tresca`. With `sigma_e`, also `m.eta_vm` and `m.eta_tresca`, and with `gamma_M` it says whether the check is met. `m.plane(25)` gives σ and τ on the plane turned 25°.

**Signs**

- σ is positive in tension. **τ_xy is positive if it points up on the right face.**
- Angles are measured from the x axis, counterclockwise.
- On the circle, τ points upwards if it tends to turn the element clockwise. So turning φ on the element is turning 2φ on the circle, **in the same direction**. X is the right face and Y, the top one.
- That is why `m.plane(0).tau` has the opposite sign to τ_xy: a τ_xy that points up on the right turns the element counterclockwise.
- To leave no doubt, `m.plane(…)` gives τ with both signs. With τ_xy = +30 MPa, `m.plane(0)` says “τ_φ = −30 MPa (in the τ_xy convention, +30)”. The second number is the τ_xy the element would have if the x axis were turned φ: positive if it points up on the face of the plane, seen as the right face. They are the same stress. `m.plane(0).tau` holds the first one.

**The two maximum τ.** The third principal stress, normal to the plane, is 0 and it counts too. If σ₁ and σ₂ have the same sign, the maximum τ is out of plane: with 100 and 60 MPa it is 50 MPa, not 20, and Tresca gives 100 MPa. `m.tau_plane` is the in-plane one and `m.tau_max`, the absolute one.

**The drawing.** `plot(m)` opens it full screen and `plot(m, file='mohr.pdf')` exports it. In LaTeX (`Ctrl+L`) it comes out in TikZ, with the values and the steps.

<img src="screenshots/mohr.svg" alt="Mohr's circle of stresses.sx in the viewer, with the element as given and turned" width="100%">

### In a beam

`v.mohr(3 [m], 5 [cm])` gives the state at a point of a [beam](#beams) with a section, with x from the left and y **from the top**. `v.mohr()` looks for the point with the largest Von Mises stress, which is not always at the top or bottom fibre: in a short I-beam it is usually where the web meets the flange.

```
q = v.mohr()                       at A, 15 mm from the top (just below)
v.mohr(0 [m], 15 [mm]).below       in the web, just below the flange
```

- Where the width changes suddenly you get both states, `.above` and `.below`. Where V, M or N jump, `.left` and `.right`.
- Positive V points down on the right face of the piece, opposite to τ_xy. That is why τ_xy = −V·Q/(I·b), and σ_x = N/A − M·y/I, with y upwards from the centroid.

**What it does not calculate**: three-dimensional stresses or stress concentrations. In a beam, neither the σ_y under a load nor the horizontal τ in the flanges.

## Buckling

`buckling` gives the load at which a compressed bar buckles, in both planes. Its data are the section, the length, E and the yield stress.

```
t = section(tube(88.9 [mm], 5 [mm]))
p = buckling(t, 4 [m], 210 [GPa], 275 [MPa], supports='fixed-free', N=20 [kN])

plane  β  L_k [m]  i [mm]  λ       σ_E [MPa]  P_cr [kN]
both   2  8        29.716  269.22  28.596     37.687

λ         269.22      both planes alike
λ_lim     86.815      where σ_E = σ_e
P_c       37.687 kN   the load at which it buckles
n         1.8844      P_c/N, with N = 20 kN
…
```

| `supports=` | β |
|---|---|
| `'fixed-free'` | 2 |
| `'pinned-pinned'` (if nothing is said) | 1 |
| `'fixed-pinned'` | 0.7 |
| `'fixed-fixed'` | 0.5 |

The number works too: `beta=0.7`.

**A value that differs between planes** goes as a pair: first the one for plane xy, in which the bar bends about the z axis (I_z), and then the one for plane xz (I_y). For example, `buckling(s, (6 [m], 3 [m]), …)`, `beta=(1, 0.5)` or `curve=('b', 'c')`. The plane with the largest slenderness governs.

**Which formula is used**

- If σ_E ≤ σ_e/2, **Euler** is valid: σ_c = σ_E = π²E/λ².
- If not, **Johnson-Ostenfeld**: σ_c = σ_e·(1 − σ_e/(4σ_E)). It never exceeds σ_e, however short the bar.
- λ_lim = π·√(E/σ_e) is the slenderness at which σ_E = σ_e. Some exercises take Euler as valid from there on. Between λ_lim and √2·λ_lim the two criteria differ: both results are shown, and `p.Pc` is the Johnson-Ostenfeld one.

**Eurocode 3.** With `curve='a'` it computes χ and N_b,Rd according to EN 1993-1-1:2005, clause 6.3.1. You choose the curve (a0, a, b, c or d), with table 6.2 of the standard. γ_M1 is 1.05 unless you give another with `gamma_M1=`: check the one in your national annex.

**Unsymmetrical sections.** If the z and y axes are not the principal ones, the bar buckles about the axis of least inertia: I₁ and I₂ are used. If the data also differ between planes, the worst case is used, with a warning.

**What it gives.** `p.Pcr`, `p.Pc`, `p.sigma_c`, `p.slenderness`, `p.lambda_lim`, `p.n`, `p.chi` and `p.Nb`, and those of each plane in `p.xy` and `p.xz`. `plot(p)` draws σ against λ, with the bar marked.

**What it does not calculate**: torsional buckling, lateral buckling of beams, plate buckling or bending with compression. Thin-walled open profiles may buckle earlier by torsion.

The sheet [`stresses.sx`](https://github.com/Dacongan/sextant/blob/main/examples/en/stresses.sx) has a point with its circle, a short beam and a strut.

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
