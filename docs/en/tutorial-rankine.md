# Rankine cycle

A steam plant works between 60 bar and 0.08 bar. Steam enters the turbine at 450 °C, and the turbine has an isentropic efficiency of 87 %. **What is the efficiency of the cycle, and how much water is needed to give 20 MW?** The data are made up.

You will learn to calculate states with `state`, use their properties and draw the cycle.

## The data

```sx
P_high = 60 [bar]
P_low = 0.08 [bar]
T_max = 450 [C]
eta_t = 0.87
W_net = 20 [MW]
```

## The states

A state needs **two properties**, any two: P and T, P and s, P and x… The quality `x` is 0 for saturated liquid and 1 for saturated vapour.

1. Condenser outlet: saturated liquid.
2. Pump outlet: at high pressure and with the same entropy, $s_2 = s_1$.
3. Turbine inlet: at 60 bar and 450 °C.
4. Turbine outlet: first the ideal one, $s_{4s} = s_3$, and then the real one.

$$\eta_t = \frac{h_3 - h_4}{h_3 - h_{4s}} \quad\Longrightarrow\quad h_4 = h_3 - \eta_t\,(h_3 - h_{4s})$$

```sx
e1 = state('Water', P=P_low, x=0)
e2 = state('Water', P=P_high, s=e1.s)
e3 = state('Water', P=P_high, T=T_max)
e4s = state('Water', P=P_low, s=e3.s)
h4 = e3.h - eta_t*(e3.h - e4s.h)            // 2258.6 kJ/kg
e4 = state('Water', P=P_low, h=h4)
e4.x                                        // 0.86778
```

With the cursor on the line of a state, its full table appears below. You can take whatever you want from each one: `e3.h`, `e3.s`, `e3.v`, `e3.T`…

The turbine ends with a quality of 0.87: 13 % of the water comes out already liquid.

## The balances

For each kilogram of water:

$$w_t = h_3 - h_4 \qquad w_p = h_2 - h_1 \qquad q_{in} = h_3 - h_2 \qquad \eta = \frac{w_t - w_p}{q_{in}}$$

```sx
w_t = e3.h - e4.h                           // 1044.4 kJ/kg
w_p = e2.h - e1.h                           // 6.0351 kJ/kg
q_in = e3.h - e2.h                          // 3123 kJ/kg
eta = (w_t - w_p)/q_in [%]                  // 33.247 %
m = W_net/(w_t - w_p) [kg/s]                // 19.262 kg/s
```

The pump uses very little compared with what the turbine gives, because it moves liquid.

## The diagram

```sx
diagram(e1, e2, e3, e4)                     // ▸ 2D plot
```

With the cursor on that line, `Ctrl+G` opens it full size. From there you can export it to PDF, SVG or PNG.

<img src="screenshots/tutorial-rankine.svg" alt="T-s diagram of the cycle in the Sextant viewer, with the water dome and the four states" width="100%">

## Your turn

What pressure would the condenser need for the efficiency to drop to 30 %?

??? tip "Solution"

    Give the efficiency as data and leave `P_low` as the unknown, with an initial value (`~`) and its limits. Then press `Ctrl+R`:

    ```sx-solve
    P_high = 60 [bar]
    T_max = 450 [C]
    eta_t = 0.87
    eta = 30 [%]
    P_low ~ 0.3 [bar]
    0.05 [bar] <= P_low <= 5 [bar]
    e1 = state('Water', P=P_low, x=0)
    e2 = state('Water', P=P_high, s=e1.s)
    e3 = state('Water', P=P_high, T=T_max)
    e4s = state('Water', P=P_low, s=e3.s)
    h4 = e3.h - eta_t*(e3.h - e4s.h)
    eta = ((e3.h - h4) - (e2.h - e1.h))/(e3.h - e2.h)
    P_low [bar]                                 // 0.27712 bar
    ```

**To go further**: [Thermodynamics](thermodynamics.md), [systems of equations](sheet.md#systems-of-equations-ctrlr) and [parametric tables](sheet.md#parametric-tables-sweep), to see how η changes with the pressure.
