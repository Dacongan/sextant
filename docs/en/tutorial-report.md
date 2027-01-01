# A report in LaTeX

You have the sheet for the [spring](tutorial-lab.md) and want to write the report **without copying a single number by hand**. If you correct a measurement tomorrow, the text changes by itself.

You need a LaTeX installation (TeX Live, MacTeX or MiKTeX).

## 1. Save the sheet

Create a folder called `sheets` and save the sheet in it as `spring.sx`:

```sx
"Spring constant (made-up data)"
F = [1, 2, 3, 4, 5] ± 0.02 [N]
d = [12.1, 24.5, 36.2, 48.9, 60.8] ± 0.5 [mm]
k_i = F/d [N/m]
fit = fit_linear(d, F)
k = fit.m [N/m]                     // 82 ± 1 N/m
readings = data_table(d, F, k_i)
line = plot(d, F, fit)
```

Only what has a name can be cited. That is why the table and the plot are stored in `readings` and `line`.

## 2. Export it

From the folder that contains `sheets`:

```console
sextant report sheets/
```

It creates `sheets/sextant.tex`, with the values, tables and plots of every sheet in the folder.

## 3. Write the document

Save this as `report.tex`, next to the `sheets` folder:

```latex
\documentclass{article}
\usepackage[T1]{fontenc}
\input{sheets/sextant}

\begin{document}
\sxsheet{spring}

The spring constant is \sx{k}. It comes from the line \sx[equation]{fit}.

\begin{table}[h]
  \centering
  \caption{Measurements}
  \sxtable{readings}
\end{table}

\begin{figure}[h]
  \centering
  \sxplot{line}
  \caption{Force and extension}
\end{figure}
\end{document}
```

Compile it with `pdflatex report.tex`. This is how it looks:

<img src="screenshots/tutorial-report.svg" alt="The compiled document: the sentence with the spring constant, the table of measurements and the plot with its line" width="80%">

## 4. Change a value

Correct a measurement in the sheet, run `sextant report sheets/` again and recompile. The text, the table and the plot all change.

Before you hand it in, `sextant report sheets/ --check` tells you if any sheet has changed and not been exported.

## What you will use most

| Write | You get |
|---|---|
| `\sx{k}` | the value with its ± and its unit |
| `\sx[value]{k}` | just the number |
| `\sx[digits=2]{k}` | with two digits of uncertainty |
| `\sxtable{readings}` | the table |
| `\sxplot[width=8cm]{line}` | the plot, at that width |

**To go further**: [Reports in LaTeX](report.md) has all the commands. To export the whole sheet with its formulas, `Ctrl+L`.
