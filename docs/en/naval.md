# Naval engineering

Hydrostatics from tabulated data, as in ship theory: waterplane, displaced volume by stations or by waterlines, and full hydrostatics from the table of offsets. Each result comes with the table of multipliers, products and sums of the chosen rule (Simpson 1/3, Simpson 3/8 or trapezoidal). The table of offsets is pasted as a matrix: `[0 0.9 1.2; 0 2.4 3.0; …]`.

!!! formula "In formulas"

    With the half-breadths $y$, the waterplane areas $A_F$ and those of the stations $A_C$:

    $$A_F = 2\int y\,\mathrm{d}x \qquad X_F = \frac{2}{A_F}\int x\,y\,\mathrm{d}x \qquad I_T = \frac{2}{3}\int y^3\,\mathrm{d}x$$

    $$\nabla = \int A_C\,\mathrm{d}x = \int A_F\,\mathrm{d}z \qquad KB = \frac{1}{\nabla}\int z\,A_F\,\mathrm{d}z \qquad BM = \frac{I}{\nabla}$$

    $$KM = KB + BM \qquad GM = KM - KG \qquad GZ = GM\,\sin\varphi \quad\text{(small angles)}$$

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

## GZ curve at large angles

!!! formula "In formulas"

    $$GZ(\varphi) = y_B\cos\varphi + (z_B - KG)\sin\varphi$$

    $(y_B, z_B)$ is the centre of buoyancy for the inclined waterline that keeps the displacement.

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
