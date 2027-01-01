# Common questions

Error messages are written exactly as Sextant shows them, so you can find them with the search box.

## Installing and opening

### The terminal cannot find `sextant`

pipx installs the program in a folder your terminal does not know about yet. Run this, **close the terminal and open it again**:

```console
pipx ensurepath
```

If it cannot find `pipx` either, install it as [its page](https://pipx.pypa.io) says.

### How do I use it on Windows?

The same as on the other systems. Use **Windows Terminal** rather than the old console, which draws lines and symbols worse. Paths are written as they are: `file='C:\Users\me\plot.pdf'`.

### On my Mac, the keys do nothing

`Ctrl` is the **`control`** key, not `cmd`. No action needs the F1 to F12 keys.

### It looks cramped or things are missing

Make the window bigger: with 120 columns and 36 rows you see everything at once. See [Terminal size](interface.md#terminal-size).

### How do I change the language?

`Ctrl+P` → *Language*, and open Sextant again. Your sheets work in both languages.

## Errors while typing

### “Invalid syntax”

It is nearly always one of these:

| You wrote | Write | Why |
|---|---|---|
| `P = 10 bar` | `P = 10 [bar]` | units go in square brackets |
| `Z = 3+4i` | `Z = 3+4j` | the imaginary unit is `j` |
| `E = 2m` | `E = 2*m` | the product sign is always written |

### “The comma separates values: decimals take a point (1.5)”

Write `2.5`, not `2,5`. In CSV files with `;` or tabs, the decimal comma is accepted.

### “Unknown name: …”

- That variable is defined **further down**. As you type, the Sheet calculates from top to bottom; with `Ctrl+R`, the order does not matter.
- Or it is misspelled: `Q` and `q` are different.
- Or it is a unit that does not exist: `[kgs]` is `[kg]`.

### “The units do not match: bar versus m”

You are adding or equating different quantities. There is nearly always a wrong unit or a missing term in the formula.

### “N/m cannot be converted to mm”

The bracket at the end converts the whole line to that unit, **unless there is already another bracket**: then it only applies to what is right before it. In `d = 3.5 [N]/k [mm]`, the `[mm]` belongs to `k`. Store the value first:

```sx-sheet
k = 82 [N/m]
F = 3.5 [N]
d = F/k [mm]                        // 42.683 mm
```

### “Give exactly two properties, for example P=10 and T=300”

Two properties fix a state. During a phase change, P and T are not enough, because they are tied together: give P and `x`, or T and `x`.

## Units and temperatures

### `[C]` or `[K]`?

`[C]` is a **temperature**: `T1 = 20 [C]`. A temperature **difference** goes in `[K]`: `dT = 60 [K]`. If you add two temperatures in °C, you get “With °C or °F that calculation is ambiguous”.

### I subtract two temperatures and the unit of the result is odd

`T2 - T1` comes out in Δ°C, and it is not simplified when you multiply. Convert the difference to kelvin:

```sx-sheet
T1 = 20 [C]
T2 = 80 [C]
dT = T2 - T1 [K]                    // 60 K
q = 4.18 [kJ/kg·K]*dT               // 250.8 kJ/kg
```

### Why does `sin(30)` give −0.988?

Because `sin`, `cos` and `tan` work in radians, as in any language. Give it the unit:

```sx-sheet
sin(30 [deg])                       // 0.5
acos(0.8) [deg]                     // 36.87 deg
```

`rect` and `pol`, however, use degrees.

### `[F]` is not Fahrenheit

`[F]` is the farad. Fahrenheit is `[ºF]`.

## Solving equations

### I want to solve for an unknown

If it is the only one in the line, the Sheet solves for it. If there are several equations, press `Ctrl+R`.

### It does not find the solution

- Give a nearby **initial value**: `T2 ~ 300 [C]`.
- Set **limits**: `0 <= x2 <= 1`.
- Check whether there are too many or too few equations: the message says so.

### There are two solutions and I get the other one

The solver gives the one closest to the initial value. Change it with `~`, or rule out the one you do not want with a limit.

## Results

### My book gives a slightly different number

- **Enthalpies and entropies**: each table chooses its own zero. Compare differences, not single values, or change the [reference](thermodynamics.md#enthalpy-and-entropy-reference).
- **Ideal gases**: the book may use a constant cp, and [`ideal_gas`](thermodynamics.md#ideal-gas) takes it as variable.
- **IPN and UPN profiles**: their flanges are tapered, and with nominal sizes the result comes out [too high](strength.md#your-profiles).

### Where do the numbers come from?

The calculations are done by well-known libraries (CoolProp, SymPy, SciPy), and the thermodynamic values are [compared with NIST](validation.md). Every material property carries its [source](materials.md).

### How do I see the steps?

Put the cursor on the line: the steps appear below, for the numerical methods, `gauss`, `laplace`, beams, sections and circuits.

## Files

### It closed without saving

Open it again. If Sextant closed unexpectedly, it offers to recover the sheet, because it keeps a copy while you type.

### Can I open an `.sx` file with another program?

Yes, it is plain text. You can read it, compare it and keep it in Git.

### My question is not here

Ask on [GitHub](https://github.com/Dacongan/sextant/issues). Paste the line that fails and the message.
