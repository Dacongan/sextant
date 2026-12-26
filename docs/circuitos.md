# Circuitos

*Disponible desde la v1.2.0.*

Un editor para dibujar circuitos con el ratón o el teclado y llevarlos a LaTeX: el código [circuitikz](https://ctan.org/pkg/circuitikz) sale listo para pegar. Se abre con `Ctrl+P` → *Circuitos* o desde la terminal:

```console
sextant circuits              # el editor, vacío
sextant filtro.sxc            # abre ese circuito; si no existe, se crea al guardar
```

<img src="capturas/circuitos.svg" alt="Editor de circuitos: una fuente de tensión continua, dos resistencias y otra girada 30 grados, unidas por cables, con sus nombres, valores y polaridades; a la derecha, la paleta de elementos y las propiedades del elegido" width="100%">

A la derecha está la paleta, con todos los elementos: conexiones (cable, nudo, tierra y terminal), pasivos (resistencia, impedancia, condensador y bobina), fuentes de tensión y de corriente, continuas y alternas, y transistor NPN. `b` la oculta. El pie enseña solo las teclas que sirven en cada momento, y se pueden pulsar con el ratón.

## Dibujar

- **Colocar**: haz clic en un elemento de la paleta y llévalo al dibujo. Cada clic pone uno; `Esc` o el clic derecho lo sueltan. También puedes arrastrarlo desde la paleta.
- **Girar**: `g` lo gira 90°, `G` al revés y `a` pide cualquier ángulo, antes o después de ponerlo.
- **Unir**: arrastra de un terminal a otro, o hasta un cable. Al acercar el ratón, el terminal se resalta (◉).
- **Intercalar**: suelta un elemento encima de un cable. El cable se corta y queda conectado a los dos lados.

Mientras lo llevas, el elemento se ve atenuado y se resaltan los terminales que quedarían conectados. Si ahí no cabe, sale en rojo y el clic no hace nada.

Con el teclado, cada elemento tiene su letra, escrita en la paleta: las flechas lo llevan y `Enter` lo pone. El cable (`c`) pide sus dos extremos. La línea de encima del pie dice siempre qué hace `Enter`.

Los puntos de la cuadrícula están a 0,5 cm. Los cables hacen el codo solos y rodean lo que haya en medio; `l` cambia a cables rectos en cualquier dirección. Los demás elementos miden al menos 1,2 cm, que es lo que ocupa su símbolo en el papel.

Dos cables conectan si acaban en el mismo punto o si uno acaba sobre el otro. Donde se juntan tres o más sale un nudo (●). Dos cables que solo se cruzan no conectan.

## Cambiar lo dibujado

Elige un elemento con un clic, con `Tab` o llevando el cursor encima. Debajo de la paleta salen sus propiedades: nombre, valor con su unidad (`10 [Ω]`, `230∠30° [V]`), nombre de su tensión y de su corriente, ángulo y qué se escribe en el dibujo. `Enter`, cambiar de casilla o pulsar en el dibujo las aplican; `Esc` las deja como estaban.

| Con el ratón | Tecla | Qué hace |
|---|---|---|
| doble clic | `Enter` | ir a las propiedades |
| arrastrar por el centro | `m` | mover; los cables se estiran y nada se desconecta |
| arrastrar un extremo del elegido | `e` | cambiar su longitud y su ángulo; ese extremo se suelta de lo que tuviera |
| | `g` · `G` | girar 90° sobre su centro, o al revés |
| | `a` | girar a un ángulo exacto, sin cambiar la longitud |
| | `x` | invertir los extremos: cambia la polaridad de una fuente |
| | `o` | pasar el nombre y el valor al otro lado, sin cambiar la polaridad |
| | `d` | duplicar: la copia sale encima, sigue al ratón y lleva nombres libres (R_1 → R_2) |
| | `Retroceso` | borrar |
| | `Ctrl+Z` · `Ctrl+Y` | deshacer · rehacer |
| rueda | `+` `-` · `f` | zoom · encajar el circuito entero en la pantalla |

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
