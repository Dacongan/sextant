# A beam

A 5 m beam, supported at both ends, carries 9 kN/m along its whole length and 15 kN at 2 m from the left support. It is a 240 × 120 mm steel I-beam with a 6 mm web and 10 mm flanges. **Does it hold, and how far does it sag?** The data are made up.

You will learn to define a section and a beam, and to read their results.

## The section

```sx
s = section(profile_I(240 [mm], 120 [mm], 6 [mm], 10 [mm]))
s.Iz [cm^4]                         // 3708.4 cm⁴
s.W1 [cm^3]                         // 309.03 cm³
```

With the cursor on the first line you see the section drawn, with its properties. The sizes are the depth, the width, the web and the flange.

## The beam

The length goes first and then the supports and loads, in any order. `x` is measured from the left.

```sx
v = beam(5 [m], support(0 [m]), support(5 [m]), distributed(9 [kN/m]), load(15 [kN], 2 [m]), section=s, E=210 [GPa], sigma_e=275 [MPa], gamma_M=1.05)
v.RA                                // 31.5 kN
v.RB                                // 28.5 kN
v.Mmax                              // 45 kN·m
v.xMmax                             // 2 m
```

Check it by hand, taking moments about the right support:

$$R_A = \frac{9\cdot 5}{2} + \frac{15\cdot 3}{5} = 31.5\ \text{kN} \qquad M(2) = 31.5\cdot 2 - \frac{9\cdot 2^2}{2} = 45\ \text{kN·m}$$

The maximum is under the load, because the shear force changes sign there.

## The diagrams

```sx
plot(v)                             // ▸ 2D plot
```

`Ctrl+G` opens them full size. Positive bending moment is drawn downwards, on the side of the fibre in tension.

<img src="screenshots/tutorial-beam.svg" alt="Shear force, bending moment and deflection diagrams of the beam in the viewer" width="100%">

## Does it hold?

$$\sigma_{\text{max}} = \frac{M_{\text{max}}}{W} \qquad \eta = \frac{\sigma_e}{\sigma_{VM}}$$

```sx
v.sigma                             // 145.62 MPa
v.Mmax/s.W1 [MPa]                   // 145.62 MPa
v.eta                               // 1.8885
v.deflection [mm]                   // -14.148 mm
5000 [mm]/abs(v.deflection)         // 353.42
```

- The maximum stress matches the calculation by hand.
- The safety factor against the yield strength is 1.89, above the $\gamma_M$ of 1.05: **it holds**.
- The deflection is negative because it goes downwards. It is one part in 353 of the length.

The full steps, with the equilibrium and the equations for each segment, appear below with the cursor on the `v` line.

## Your turn

How wide must the flanges be for the stress not to exceed 100 MPa?

??? tip "Solution"

    Leave the width `b` as the unknown, set the stress and press `Ctrl+R`:

    ```sx-solve
    s = section(profile_I(240 [mm], b, 6 [mm], 10 [mm]))
    v = beam(5 [m], support(0 [m]), support(5 [m]), distributed(9 [kN/m]), load(15 [kN], 2 [m]), section=s)
    v.sigma = 100 [MPa]
    b ~ 120 [mm]
    b [mm]                              // 183.91 mm
    ```

**To go further**: [Strength of materials](strength.md), with statically indeterminate beams, Mohr's circle and buckling, and [Structures](structures.md), to draw it in LaTeX.
