# Un informe en LaTeX

Tienes la hoja del [muelle](tutorial-laboratorio.md) y quieres escribir la memoria **sin copiar ni un número a mano**. Si mañana corriges una medida, el texto cambia solo.

Necesitas una instalación de LaTeX (TeX Live, MacTeX o MiKTeX).

## 1. Guarda la hoja

Crea una carpeta `hojas` y guarda dentro la hoja como `muelle.sx`:

```sx
"Constante de un muelle (datos inventados)"
F = [1, 2, 3, 4, 5] ± 0.02 [N]
d = [12.1, 24.5, 36.2, 48.9, 60.8] ± 0.5 [mm]
k_i = F/d [N/m]
aj = ajuste_lineal(d, F)
k = aj.m [N/m]                      // 82 ± 1 N/m
datos = tabla_datos(d, F, k_i)
recta = plot(d, F, aj)
```

Solo se puede citar lo que tiene nombre. Por eso la tabla y la gráfica se guardan en `datos` y `recta`.

## 2. Expórtala

Desde la carpeta que contiene `hojas`:

```console
sextant informe hojas/
```

Crea `hojas/sextant.tex`, con los valores, las tablas y las gráficas de todas las hojas de la carpeta.

## 3. Escribe el documento

Guarda esto como `memoria.tex`, al lado de la carpeta `hojas`:

```latex
\documentclass{article}
\usepackage[T1]{fontenc}
\input{hojas/sextant}

\begin{document}
\sxhoja{muelle}

La constante del muelle es \sx{k}. Sale de la recta \sx[ecuacion]{aj}.

\begin{table}[h]
  \centering
  \caption{Medidas del ensayo}
  \sxtabla{datos}
\end{table}

\begin{figure}[h]
  \centering
  \sxgrafica{recta}
  \caption{Fuerza y alargamiento}
\end{figure}
\end{document}
```

Compila con `pdflatex memoria.tex`. Así sale:

<img src="capturas/tutorial-informe.svg" alt="El documento compilado: la frase con la constante del muelle, la tabla de medidas y la gráfica con su recta" width="80%">

## 4. Cambia un dato

Corrige una medida en la hoja, repite `sextant informe hojas/` y compila otra vez. Cambian el texto, la tabla y la gráfica.

Antes de entregar, `sextant informe hojas/ --check` te dice si alguna hoja ha cambiado sin exportar.

## Lo que más se usa

| Escribe | Sale |
|---|---|
| `\sx{k}` | el valor con su ± y su unidad |
| `\sx[valor]{k}` | solo el número |
| `\sx[cifras=2]{k}` | con dos cifras de incertidumbre |
| `\sxtabla{datos}` | la tabla |
| `\sxgrafica[width=8cm]{recta}` | la gráfica, a ese ancho |

**Para seguir**: [Informes en LaTeX](informe.md) tiene todas las órdenes. Para exportar la hoja entera con sus fórmulas, `Ctrl+L`.
