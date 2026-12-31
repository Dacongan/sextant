# Reports in LaTeX

Write `\sx{P}` in your document and you get the value of `P` from your sheet, with its ± and its unit. If the sheet changes, export it again and the text changes: no numbers to copy by hand.

## In five lines

Save this sheet as `sheets/motor.sx`:

```text
V = 230 ± 2 [V]
R = 50 ± 1 [ohm]
P [W] = V^2/R
```

Export it, from the folder that contains `sheets`:

```console
sextant report sheets/
```

And compile this document, saved next to `sheets`:

```latex
\documentclass{article}
\input{sheets/sextant}
\begin{document}
\sxsheet{motor} The power is \sx{P}.
\end{document}
```

You get “The power is (1060 ± 30) W.”. There is a complete lab report, with made-up data, in [`examples/en/report/`](https://github.com/Dacongan/sextant/tree/main/examples/en/report). This is its first page: the table, the equation and every number with ± come from the sheet.

<img src="screenshots/report.svg" alt="First page of the example report: table of readings with their uncertainty, equation of the fit and conclusion" width="70%">

## Exporting

`sextant report sheets/` (or `sextant informe`) writes a single file, `sheets/sextant.tex`, with every `.sx` sheet in that folder, and their plots next to it. Subfolders do not count.

- **The second time, it only exports what has changed**: the sheet, a CSV it reads, the version of Sextant, the language, or the digits and the decimal comma from `Ctrl+P`. File dates do not count.
- **`--check` writes nothing**: it says which sheets have changed and are not exported, and ends with an error if there are any. Use it before handing in your work.
- **If a sheet has an error**, it is not exported: what there was of it stays, the others are exported and the command ends with an error.
- **If you have edited `sextant.tex` by hand**, it is not overwritten, and neither is an image that is not its own. With `--force`, they are.
- A CSV is looked for where you run the command and, if it is not there, next to the sheet.
- Inside `sextant.tex`, a comment says which file each sheet comes from and when it was exported.

In the document, put `\input{sheets/sextant}` in the preamble, after your packages. It loads `amsmath`, `booktabs`, `graphicx` and `siunitx` (from 2021 or later) itself if you have not. With `pdflatex`, also add `\usepackage[T1]{fontenc}`.

## Citing a value

| In the document | You get |
|---|---|
| `\sxsheet{motor}` | nothing: from here on, the names are from `motor.sx` |
| `\sx{P}` | (1060 ± 30) W |
| `\sx{pump/P}` | the `P` from `pump.sx`, without changing sheet |
| `\sx[value]{P}` | 1060 |
| `\sx[u]{P}` | 30 |
| `\sx[unit]{P}` | W |
| `\sx[digits=2]{P}` | (1058 ± 28) W |
| `\sx[value, digits=2]{P}` | 1058 |

- **The name goes as it is written in the sheet**, also with accents, subscripts or Greek letters: `\sx{P_1}`, `\sx{η}`.
- **You always have to say the sheet**, with `\sxsheet` or in front of the name, even if there is only one. That way, adding another one does not change any number silently.
- **The digits**: with a ±, 1 or 2, which are those of the uncertainty. Without it, 1 to 6 significant figures.
- **It works in the text, in formulas, in headings and in captions.**
- **The decimal comma or point** is set by your document, with `\sisetup{output-decimal-marker={.}}`.
- **If a name does not exist**, LaTeX gives an error that says so, and the PDF shows **??P??**: never a gap.
- Only a single number can be cited. From a state, a matrix or a column, first save what you want in the sheet: `h1 = e1.h`, `V1 = V[0]`.

## Tables, plots and equations

In the sheet, give them a name:

```text
readings = data_table(V, I, R)
f = fit_linear(I, V)
line = plot(I, V, f)
```

| In the document | You get |
|---|---|
| `\sxtable{readings}` | the table; also that of a `sweep(...)` or of the parameters of a fit, `\sxtable{f}` |
| `\sxplot{line}` | the plot; `\sxplot[width=8cm]{line}` changes its size |
| `\sx[equation]{f}` | the equation of the fit: V = (10.0 ± 0.1) Ω · I + (0.01 ± 0.03) V |

You only get the table or the image. The environment, the caption and the label are yours:

```latex
\begin{figure}
  \centering
  \sxplot{line}
  \caption{Voltage and current}
\end{figure}
```

- **The size of the plot** is 12 × 8 cm, or that of `file='g.pdf 14x7'` if the line has it.
- **The decimal comma of the plot** cannot come from your document, because it is an image: write `file='comma'` in the line, or choose it for all of them with `Ctrl+P`.
- **The plot is found by itself**, whether your document is in the folder above, in the same one or in another (`\input{../sheets/sextant}`). If not, the error asks you to say once where it is: `\sxfolder{sheets}`.
- **Two pieces cannot have the same name**: two plots with the same name give an error when exporting.

The commands also have their Spanish names: `\sxhoja`, `\sxtabla`, `\sxgrafica`, `\sxcarpeta`, and `valor`, `unidad`, `cifras` and `ecuacion`. Both always work.

To export a whole sheet, with its formulas, use [`sextant latex`](sheet.md#exporting-to-latex).
