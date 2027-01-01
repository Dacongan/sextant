# Laboratory data

You hang weights from a spring and measure how far it stretches. **What is its constant, and with what uncertainty?** The data are made up.

You will learn to write columns of data with their ±, fit a line and plot it.

$$F = k\,d$$

## The measurements

A column is a list in square brackets, followed by the ± and the unit:

```sx
F = [1, 2, 3, 4, 5] ± 0.02 [N]
d = [12.1, 24.5, 36.2, 48.9, 60.8] ± 0.5 [mm]
```

If you have the data in a CSV, `columns('data.csv')` reads them.

## The constant, point by point

Operations are done row by row, and the ± is propagated for you:

```sx
k_i = F/d [N/m]                     // [83 ± 4, 82 ± 2, 83 ± 1, 81.8 ± 0.9, 82.2 ± 0.8] N/m
mean(k_i)                           // 82.2 ± 0.9 N/m
```

The first points have more uncertainty: half a millimetre matters a lot when the spring has only stretched twelve.

## The line

Fitting a line to all the points is better than the mean. The slope is the constant:

$$F = m\,d + b \qquad m = \frac{\sum (d_i - \bar d)(F_i - \bar F)}{\sum (d_i - \bar d)^2}$$

```sx
fit = fit_linear(d, F)
k = fit.m [N/m]                     // 82 ± 1 N/m
fit.b                               // 0.00 ± 0.05 N
fit.r2                              // 0.9999 ± 0.0003
```

- **k = 82 ± 1 N/m.**
- The intercept is zero within its uncertainty, as it should be: with no weight, the spring does not stretch.
- There are two possible uncertainties: the one from the ± of each reading and the one from the scatter of the points around the line. Sextant shows both and keeps the larger one.

## The table and the plot

```sx
readings = data_table(d, F, k_i)
line = plot(d, F, fit)              // ▸ 2D plot
```

`Ctrl+G` on the `line` line opens the plot, with its error bars.

<img src="screenshots/tutorial-lab.svg" alt="Measured points and the fitted line in the Sextant viewer" width="100%">

## Your turn

How far would the spring stretch with 3.5 N?

??? tip "Solution"

    Divide by the constant. The ± of `k` is propagated:

    ```sx
    F_2 = 3.5 [N]
    d_2 = F_2/k [mm]                    // 42.6 ± 0.6 mm
    ```

**To go further**: take these numbers to your report with [A report in LaTeX](tutorial-report.md), or see the other fits in [Statistics](statistics.md) and instrument errors in [Columns of data](sheet.md#columns-of-data).
