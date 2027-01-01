# Strength of materials

## Sections

!!! formula "Centroid, parallel axes and principal axes"

    $$y_c = \frac{\sum A_i\,y_i}{\sum A_i} \qquad I_z = \sum\left(I_{z,i} + A_i\,d_{y,i}^2\right) \qquad W = \frac{I_z}{y_{\text{max}}} \qquad i_z = \sqrt{\frac{I_z}{A}}$$

    $$I_{1,2} = \frac{I_z + I_y}{2} \pm \sqrt{\left(\frac{I_z - I_y}{2}\right)^2 + I_{zy}^2}$$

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

!!! formula "Shear"

    $$Q(y) = A'\,\bar y' \qquad \tau = \frac{V\,Q}{I_z\,b}$$

    $A'$ is the area above the fibre and $\bar y'$, the distance from its centroid to the neutral axis.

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

!!! formula "In formulas"

    $$\frac{\mathrm{d}V}{\mathrm{d}x} = -q \qquad \frac{\mathrm{d}M}{\mathrm{d}x} = V \qquad E\,I_z\,v'' = M$$

    $$\sigma = \frac{N}{A} - \frac{M\,y}{I_z} \qquad \tau = \frac{V\,Q}{I_z\,b} \qquad f = \frac{V\,Q}{I_z}$$

    With $q$ downwards, and $y$ and $v$ upwards from the centroid.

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

!!! formula "In formulas"

    $$\sigma_{1,2} = \frac{\sigma_x + \sigma_y}{2} \pm \sqrt{\left(\frac{\sigma_x - \sigma_y}{2}\right)^2 + \tau_{xy}^2} \qquad \tan 2\theta = \frac{2\,\tau_{xy}}{\sigma_x - \sigma_y}$$

    $$\sigma_{VM} = \sqrt{\sigma_x^2 - \sigma_x\sigma_y + \sigma_y^2 + 3\,\tau_{xy}^2} \qquad \sigma_{\text{Tresca}} = 2\,\tau_{\text{max}}$$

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

!!! formula "In formulas"

    $$L_k = \beta L \qquad \lambda = \frac{L_k}{i} \qquad \sigma_E = \frac{\pi^2 E}{\lambda^2} \qquad \lambda_{\text{lim}} = \pi\sqrt{\frac{E}{\sigma_e}}$$

    $$\sigma_c = \begin{cases} \sigma_E & \text{if } \sigma_E \le \sigma_e/2 \quad\text{(Euler)} \\[4pt] \sigma_e\left(1 - \dfrac{\sigma_e}{4\,\sigma_E}\right) & \text{otherwise (Johnson-Ostenfeld)} \end{cases}$$

    With Eurocode 3, with $\bar\lambda = \lambda/\lambda_{\text{lim}}$ and the imperfection $\alpha$ of the chosen curve. If $\bar\lambda \le 0.2$, $\chi = 1$:

    $$\Phi = \tfrac{1}{2}\left[1 + \alpha\,(\bar\lambda - 0.2) + \bar\lambda^2\right] \qquad \chi = \frac{1}{\Phi + \sqrt{\Phi^2 - \bar\lambda^2}} \le 1 \qquad N_{b,Rd} = \frac{\chi\,A\,\sigma_e}{\gamma_{M1}}$$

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
