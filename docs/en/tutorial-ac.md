# AC circuit

A motor behaves like a 12 Ω resistor in series with a 40 mH coil, connected to 230 V at 50 Hz. **How much does it consume, and which capacitor in parallel raises its power factor to 0.95?** The data are made up.

You will learn to work with phasors and to go between rectangular and polar form.

## The impedance

$$Z = R + \mathrm{j}\,\omega L \qquad \omega = 2\pi f$$

```sx
U = rect(230 [V], 0)
f = 50 [Hz]
R = 12 [ohm]
L = 40 [mH]
w = 2*pi*f [rad/s]                  // 314.16 rad/s
Z = R + j*w*L                       // (12 + 12.566j  =  17.376 ∠ 46.32°) Ω
```

- `j` is the imaginary unit.
- `rect(magnitude, angle)` makes a phasor from its magnitude and its angle, **in degrees**.
- Every complex number is shown in rectangular and polar form. `pol` gives just the magnitude and the angle.

## The current and the powers

With rms values:

$$I = \frac{U}{Z} \qquad S = U\,I^{*} = P + \mathrm{j}\,Q \qquad \cos\varphi = \frac{P}{|S|}$$

```sx
I = U/Z                             // (9.1417 - 9.5732j  =  13.237 ∠ -46.32°) A
pol(I)                              // (13.237 A, -46.321)
S = power(U, I)                     // (2.1026 + 2.2018j  =  3.0445 ∠ 46.32°) kVA
P = re(S) [kW]                      // 2.1026 kW
Q = im(S) [kVAr]                    // 2.2018 kVAr
pf = re(S)/abs(S)                   // 0.69062
```

The current lags the voltage by 46°. `Q` is positive because the load is inductive.

## The capacitor

The active power does not change. The capacitor supplies the excess reactive power:

$$Q_2 = P\tan(\arccos 0.95) \qquad C = \frac{Q - Q_2}{\omega\,U^2}$$

```sx
Q_2 = P*tan(acos(0.95)) [kVAr]      // 0.69109 kVAr
C = (Q - Q_2)/(w*abs(U)^2) [uF]     // 90.904 μF
```

## The check

With the capacitor in place, the mains gives the sum of the two currents:

```sx
I_C = U*j*w*C                       // (6.5684j  =  6.5684 ∠ 90.00°) A
I_T = I + I_C                       // (9.1417 - 3.0047j  =  9.6228 ∠ -18.19°) A
S_T = power(U, I_T)                 // (2.1026 + 0.69109j  =  2.2133 ∠ 18.19°) kVA
re(S_T)/abs(S_T)                    // 0.95
```

The power factor is the one we asked for, and the mains current drops from 13.2 A to 9.6 A with the same motor.

## Your turn

Which capacitor would give a power factor of 1?

??? tip "Solution"

    The capacitor has to supply all the reactive power: $C = Q/(\omega U^2)$. Add to the sheet:

    ```sx
    C_1 = Q/(w*abs(U)^2) [uF]           // 132.49 μF
    ```

**To go further**: [Electricity and phasors](electricity.md), with three-phase loads and power factor correction, and [Circuits](circuits.md), where you draw the circuit and it is solved with its steps.
