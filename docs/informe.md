# Informes en LaTeX

Escribe `\sx{P}` en tu documento y sale el valor de `P` de tu hoja, con su ± y su unidad. Si cambia la hoja, la exportas otra vez y cambia el texto: no hay que copiar números a mano.

## En cinco líneas

Guarda esta hoja como `hojas/motor.sx`:

```text
V = 230 ± 2 [V]
R = 50 ± 1 [ohm]
P [W] = V^2/R
```

Expórtala, desde la carpeta que contiene `hojas`:

```console
sextant informe hojas/
```

Y compila este documento, guardado junto a `hojas`:

```latex
\documentclass{article}
\input{hojas/sextant}
\begin{document}
\sxhoja{motor} La potencia es \sx{P}.
\end{document}
```

Sale «La potencia es (1060 ± 30) W.». Hay un informe de prácticas completo, con datos inventados, en [`examples/informe/`](https://github.com/Dacongan/sextant/tree/main/examples/informe). Esta es su primera página: la tabla, la ecuación y todos los números con ± salen de la hoja.

<img src="capturas/informe.svg" alt="Primera página del informe de ejemplo: tabla de lecturas con su incertidumbre, ecuación del ajuste y conclusión" width="70%">

## Exportar

`sextant informe hojas/` (o `sextant report`) escribe un solo archivo, `hojas/sextant.tex`, con todas las hojas `.sx` de esa carpeta, y sus gráficas al lado. Las subcarpetas no cuentan.

- **La segunda vez, solo exporta lo que ha cambiado**: la hoja, un CSV que lee, la versión de Sextant, el idioma, o las cifras y la coma decimal de `Ctrl+P`. Las fechas de los archivos no cuentan.
- **`--check` no escribe nada**: dice qué hojas han cambiado sin exportar y termina con error si hay alguna. Úsalo antes de entregar.
- **Si una hoja tiene un error**, no se exporta: se queda lo que había de ella, las demás sí se exportan y la orden termina con error.
- **Si has cambiado `sextant.tex` a mano**, no lo sobrescribe, y tampoco una imagen que no es suya. Con `--force`, sí.
- Un CSV se busca donde ejecutas la orden y, si no está, junto a la hoja.
- Dentro de `sextant.tex`, un comentario dice de qué archivo sale cada hoja y cuándo se exportó.

En el documento, pon `\input{hojas/sextant}` en el preámbulo, después de tus paquetes. Él mismo carga `amsmath`, `booktabs`, `graphicx` y `siunitx` (de 2021 o posterior) si no lo has hecho tú. Con `pdflatex`, pon también `\usepackage[T1]{fontenc}`.

## Citar un valor

| En el documento | Sale |
|---|---|
| `\sxhoja{motor}` | nada: desde aquí, los nombres son de `motor.sx` |
| `\sx{P}` | (1060 ± 30) W |
| `\sx{bomba/P}` | la `P` de `bomba.sx`, sin cambiar de hoja |
| `\sx[valor]{P}` | 1060 |
| `\sx[u]{P}` | 30 |
| `\sx[unidad]{P}` | W |
| `\sx[cifras=2]{P}` | (1058 ± 28) W |
| `\sx[valor, cifras=2]{P}` | 1058 |

- **El nombre va tal como está escrito en la hoja**, también con tildes, eñes, subíndices o letras griegas: `\sx{P_1}`, `\sx{η}`, `\sx{año}`.
- **Siempre hay que decir la hoja**, con `\sxhoja` o delante del nombre, aunque solo haya una. Así, añadir otra no cambia ningún número sin avisar.
- **Las cifras**: con ±, 1 o 2, que son las de la incertidumbre. Sin ±, de 1 a 6 cifras significativas.
- **Vale en el texto, en fórmulas, en títulos y en pies de figura.**
- **La coma o el punto** los pone tu documento, con `\sisetup{output-decimal-marker={,}}`.
- **Si un nombre no existe**, LaTeX da un error que lo dice, y en el PDF sale **??P??**: nunca un hueco.
- Solo se cita un número suelto. De un estado, una matriz o una columna, guarda antes en la hoja lo que quieras: `h1 = e1.h`, `V1 = V[0]`.

## Tablas, gráficas y ecuaciones

En la hoja, ponles un nombre:

```text
lecturas = tabla_datos(V, I, R)
f = ajuste_lineal(I, V)
recta = plot(I, V, f)
```

| En el documento | Sale |
|---|---|
| `\sxtabla{lecturas}` | la tabla; también la de un `barrido(...)` o la de los parámetros de un ajuste, `\sxtabla{f}` |
| `\sxgrafica{recta}` | la gráfica; `\sxgrafica[width=8cm]{recta}` cambia su tamaño |
| `\sx[ecuacion]{f}` | la ecuación del ajuste: V = (10.0 ± 0.1) Ω · I + (0.01 ± 0.03) V |

Sale solo la tabla o la imagen. El entorno, el pie y la etiqueta los pones tú:

```latex
\begin{figure}
  \centering
  \sxgrafica{recta}
  \caption{Tensión y corriente}
\end{figure}
```

- **El tamaño de la gráfica** es de 12 × 8 cm, o el de `file='g.pdf 14x7'` si la línea lo lleva.
- **La coma decimal de la gráfica** no la puede poner tu documento, porque es una imagen: escribe `file='coma'` en la línea, o elígela para todas con `Ctrl+P`.
- **La gráfica se encuentra sola**, esté tu documento en la carpeta de encima, en la misma o en otra (`\input{../hojas/sextant}`). Si no, el error te pide que digas una vez dónde está: `\sxcarpeta{hojas}`.
- **Dos piezas no pueden llamarse igual**: dos gráficas con el mismo nombre dan un error al exportar.

Las órdenes tienen también su nombre en inglés: `\sxsheet`, `\sxtable`, `\sxplot`, `\sxfolder`, y `value`, `unit`, `digits` y `equation`. Valen siempre las dos.

Para exportar una hoja entera, con sus fórmulas, usa [`sextant latex`](hoja.md#exportar-a-latex).
