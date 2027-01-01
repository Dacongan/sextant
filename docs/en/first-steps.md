# First steps

From nothing to your first calculation sheet, in about 10 minutes. All you need is a terminal.

## 1. Install Sextant

With [Python 3.11 or later](https://www.python.org/downloads/) and [pipx](https://pipx.pypa.io):

```console
pipx install sextant-eng
```

Check that it works:

```console
$ sextant calc "2+2"
4
```

If the terminal cannot find `sextant`, see [Common questions](questions.md#the-terminal-cannot-find-sextant).

## 2. Open the Sheet

Type `sextant`. The **Sheet** opens: you write on the left, and the result of each line appears on the right.

Start with this: how much energy it takes to heat 2 kg of water by 60 degrees.

$$Q = m\,c_p\,\Delta T$$

```sx
"Heating water"
m = 2 [kg]                // 2 kg
cp = 4.18 [kJ/kg·K]       // 4.18 kJ/kg·K
dT = 60 [K]               // 60 K
Q = m*cp*dT               // 501.6 kJ
```

What comes after `//` is what you will see on the right. It is a comment: you can copy the whole block and paste it.

You have already used the three rules that matter most:

- **Units always go in square brackets**: `2 [kg]`. That is why `m` can be a variable and not a metre.
- **A temperature difference goes in `[K]`**. `[C]` is for a temperature: `T1 = 20 [C]`.
- **Comments go in double quotes** or after `//`.

## 3. Change the unit

Put the unit you want after a variable. And how long does a 1500 W kettle take?

```sx
Q [kWh]                   // 0.13933 kWh
P = 1500 [W]              // 1500 W
t = Q/P [min]             // 5.5733 min
```

A bracket at the end of the line converts the whole result to that unit. If it does not match, Sextant says so: try `t = Q/P [m]`.

Now change `2 [kg]` to `3 [kg]`. The lines that depend on `m` are recalculated on their own.

<img src="screenshots/first-steps.svg" alt="The Sheet with the lines of this example on the left and the result of each one on the right" width="100%">

## 4. Solve it backwards

You want it to take 4 minutes: what power do you need? Do not rearrange anything. Write the equation the way you know it and press **`Ctrl+R`**:

```sx-solve
m = 2 [kg]
cp = 4.18 [kJ/kg·K]
dT = 60 [K]
Q = m*cp*dT
t = 4 [min]
Q = P*t
P [kW]                    // 2.09 kW
```

With `Ctrl+R`, the lines with `=` are equations and can go **in any order**. Sextant finds the unknowns, and warns you if there are too many or too few equations.

## 5. Add the uncertainty

If a value is a measurement, give it its `±` (or `+/-`, if it is not on your keyboard):

```sx-sheet
m = 2 ± 0.05 [kg]
cp = 4.18 [kJ/kg·K]
dT = 60 ± 1 [K]
Q = m*cp*dT               // 500 ± 20 kJ
```

The result is already rounded. With the cursor on the `Q` line, you see below how much each value contributes.

## 6. Find a function

There is no need to remember names:

- **`Ctrl+F`** opens the function menu. Pick one, fill in the boxes and `Enter` writes it in the Sheet.
- **`Tab`** completes a half-typed name: `fit_l` + `Tab`.
- **`Ctrl+P`** opens the tools with their own screen: Thermodynamics, Psychrometrics, Circuits, Structures, Materials…

Try the enthalpy of steam at 10 bar and 300 °C: `Ctrl+F`, *Thermodynamics*, `state`. You can also type it:

```sx-sheet
h1 = state('Water', P=10 [bar], T=300 [C]).h      // 3051.6 kJ/kg
```

## 7. Save and export

| Key | What it does |
|---|---|
| `Ctrl+S` | saves the sheet to an `.sx` file |
| `Ctrl+O` | opens another one |
| `Ctrl+L` | exports it to LaTeX, with its formulas |
| `Ctrl+Q` | quits; if there are unsaved changes, it asks |

On a Mac, `Ctrl` is the `control` key, not `cmd`.

## What next

- Follow a [tutorial](tutorials.md) for your subject: each one solves a whole problem.
- Keep the [cheat sheet](cheat-sheet.md) at hand.
- If something does not work, see the [common questions](questions.md).
