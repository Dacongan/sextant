# Electricity and phasors

## Complex numbers

!!! formula "In formulas"

    $$z = a + b\,\mathrm{j} = r\angle\varphi \qquad r = \sqrt{a^2 + b^2} \qquad \varphi = \operatorname{atan2}(b, a)$$

    $$\frac{1}{Z} = \frac{1}{Z_1} + \frac{1}{Z_2} + \dots \qquad S = U\,I^{*} = P + \mathrm{j}\,Q$$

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

!!! formula "AC impedances"

    $$\omega = 2\pi f \qquad Z_R = R \qquad Z_L = \mathrm{j}\,\omega L \qquad Z_C = \frac{1}{\mathrm{j}\,\omega C} \qquad \cos\varphi = \frac{P}{|S|}$$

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

!!! formula "In formulas"

    With a star and an ideal line, the voltage between neutrals comes from the admittances $Y_k = 1/Z_k$ of the phases and that of the neutral, $Y_N$, which is 0 if there is no neutral:

    $$U_{N'N} = \frac{Y_R\,U_{RN} + Y_S\,U_{SN} + Y_T\,U_{TN}}{Y_R + Y_S + Y_T + Y_N} \qquad U_{NN'} = -\,U_{N'N}$$

    $$U_{R'N'} = U_{RN} + U_{NN'} \qquad I_R = Y_R\,U_{R'N'} \qquad S = \sum_k U_k\,I_k^{*}$$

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

!!! formula "In formulas"

    With an ideal line, to go from $\varphi_1$ to $\varphi_2$ with a line voltage $U$:

    $$Q_c = P\,(\tan\varphi_1 - \tan\varphi_2) \qquad C_\Delta = \frac{Q_c}{3\,\omega\,U^2} \qquad C_\lambda = 3\,C_\Delta$$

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
