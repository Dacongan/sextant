# Circuitos

*Disponible desde la v1.2.0.*

Un editor para dibujar circuitos con el teclado o el ratón y llevarlos a LaTeX: el código [circuitikz](https://ctan.org/pkg/circuitikz) sale listo para pegar. Se abre con `Ctrl+P` → *Circuitos* o desde la terminal:

```console
sextant circuits              # el editor, vacío
sextant filtro.sxc            # abre ese circuito; si no existe, se crea al guardar
```

<img src="capturas/circuitos.svg" alt="Editor de circuitos: una fuente de tensión continua, dos resistencias y otra girada 30 grados, unidas por cables, con sus nombres, valores y polaridades" width="100%">

De momento hay cables, resistencias y fuentes de tensión y de corriente, continuas y alternas.

## Dibujar

1. Pulsa la tecla del elemento: `c` cable, `r` resistencia, `v` o `V` fuente de tensión continua o alterna, `i` o `I` fuente de corriente continua o alterna.
2. `Enter` pone el primer extremo donde está el cursor. Muévelo con las flechas y pulsa `Enter` otra vez.
3. `Esc` suelta la herramienta.

Con el ratón, arrastra de un extremo al otro. La línea de abajo dice siempre qué herramienta está activa y qué hace `Enter`.

Los puntos de la cuadrícula están a 0,5 cm. Los cables hacen el codo solos y rodean lo que haya en medio; `l` cambia a cables rectos en cualquier dirección. Los demás elementos miden al menos 1,2 cm, que es lo que ocupa su símbolo en el papel.

Dos cables conectan si acaban en el mismo punto o si uno acaba sobre el otro. Donde se juntan tres o más sale un nudo (●). Dos cables que solo se cruzan no conectan.

## Cambiar lo dibujado

Elige un elemento con `Tab`, con un clic o llevando el cursor encima.

| Tecla | Qué hace |
|---|---|
| `Enter` o doble clic | cambia el nombre, el valor (con su unidad: `10 [Ω]`, `230∠30° [V]`), el nombre de su tensión y de su corriente, y qué se escribe: nombre, valor o ambos |
| `m`, o arrastrar por el centro | mover; los cables se estiran y nada se desconecta |
| `e`, o arrastrar por un extremo | alargar; ese extremo se suelta de lo que tuviera |
| `g` | girar 90° alrededor del extremo más cercano al cursor |
| `a` | girar a un ángulo exacto, sin cambiar la longitud. El cursor y el ratón se enganchan después a ese extremo, aunque no caiga en la cuadrícula |
| `x` | invertir los extremos: cambia la polaridad de una fuente |
| `o` | pasar el nombre y el valor al otro lado, sin cambiar la polaridad |
| `d` | duplicar: la copia sigue al cursor hasta `Enter` y lleva nombres libres (R_1 → R_2) |
| `Retroceso` | borrar |
| `Ctrl+Z` · `Ctrl+Y` | deshacer · rehacer |
| `+` `-` o la rueda · `f` | zoom · encajar el circuito entero en la pantalla |

### Varios a la vez

`Espacio` pone en el grupo el elemento elegido, o lo quita; `Ctrl+A` los elige todos, y arrastrar desde un hueco elige los que queden enteros dentro del recuadro. `m`, `g`, `d`, `o` y `Retroceso` actúan sobre todo el grupo y cuentan como un solo paso para deshacer. Un grupo gira alrededor de su centro, así que con cuatro giros vuelve a su sitio. `Esc` lo suelta.

## Signos

En una resistencia, la corriente va del primer extremo al segundo y entra por el +. En una fuente sale por el +, que está en el segundo extremo. `x` lo invierte.

## Llevarlo a LaTeX

- `Ctrl+L` copia el código. Funciona en las terminales que admiten OSC 52 y, en macOS, en cualquiera.
- `Ctrl+E` lo guarda en un `.tex`, como fragmento para `\input` o como documento completo.
- `p` lo compila y abre el PDF en tu visor. Hace falta tener LaTeX instalado (`pdflatex`). Se compila en una carpeta temporal y sin permiso para ejecutar otros programas.

El código lleva todo su estilo dentro, así que sale igual en cualquier documento. El preámbulo necesita `\usepackage{amsmath, siunitx, circuitikz}`, con circuitikz 1.4.6 (2022) o posterior.

Si el circuito tiene un error (dos elementos con el mismo nombre, uno que tapa a otro…), la línea de avisos lo dice. Puedes seguir dibujando y guardarlo, pero no sacar el código hasta arreglarlo.

## Guardar

`Ctrl+S` guarda y `Ctrl+O` abre. Los circuitos van en archivos `.sxc`: texto en JSON, con un elemento por línea. Un archivo dañado o de un Sextant más nuevo no se abre, y Sextant no lo sobrescribe sin preguntar; tampoco uno que otro programa haya cambiado mientras lo tenías abierto.

Con cambios sin guardar (● en el título), Sextant pregunta antes de salir o de abrir otro. Además mantiene una copia de recuperación, como [la de la Hoja](interfaz.md#cambios-sin-guardar), que se renueva con cada cambio.
