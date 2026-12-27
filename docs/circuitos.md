# Circuitos

*Disponible desde la v1.2.0.*

Un editor para dibujar circuitos con el ratón o el teclado, [resolverlos](#resolver) y llevarlos a LaTeX: el código [circuitikz](https://ctan.org/pkg/circuitikz) sale listo para pegar. Se abre con `Ctrl+P` → *Circuitos* o desde la terminal:

```console
sextant circuits              # el editor, vacío
sextant filtro.sxc            # abre ese circuito; si no existe, se crea al guardar
```

<img src="capturas/circuitos.svg" alt="Editor de circuitos: una fuente de tensión, una de corriente y tres resistencias, una de ellas girada 30 grados, con sus nombres, valores y polaridades; a la derecha, la paleta de elementos y las propiedades del elegido" width="100%">

A la derecha está la paleta, con [todos los elementos](#elementos) por grupos. Un clic en un grupo lo pliega o lo despliega, y `/` busca por el nombre: `/`, «volti», `Enter`, y ya tienes el voltímetro en la mano. `b` la oculta. El pie enseña solo las teclas que sirven en cada momento, y se pueden pulsar con el ratón.

## Dibujar

- **Colocar**: haz clic en un elemento de la paleta y llévalo al dibujo. Cada clic pone uno; `Esc` o el clic derecho lo sueltan. También puedes arrastrarlo desde la paleta.
- **Girar**: `g` lo gira 90°, `G` al revés y `a` pide cualquier ángulo, antes o después de ponerlo.
- **Reflejar**: `y` refleja de izquierda a derecha un transistor, un operacional o cualquier otro símbolo de más de dos terminales, también antes de ponerlo. Para tener un operacional con el + arriba y la salida a la derecha: `y`, `g`, `g`.
- **Unir**: arrastra de un terminal a otro, o hasta un cable. Al acercar el ratón, el terminal se resalta (◉).
- **Intercalar**: suelta un elemento encima de un cable. El cable se corta y queda conectado a los dos lados.

Mientras lo llevas, el elemento se ve atenuado y se resaltan los terminales que quedarían conectados. Si ahí no cabe, sale en rojo y el clic no hace nada.

Con el teclado, los elementos más usados tienen su letra, escrita en la paleta, y los demás se cogen con `/`: las flechas lo llevan y `Enter` lo pone. El cable (`c`) pide sus dos extremos. La línea de encima del pie dice siempre qué hace `Enter`.

Los puntos de la cuadrícula están a 0,5 cm. Los cables hacen el codo solos y rodean lo que haya en medio; `l` cambia a cables rectos en cualquier dirección. Los demás elementos miden al menos 1,2 cm, que es lo que ocupa su símbolo en el papel.

Dos cables conectan si acaban en el mismo punto o si uno acaba sobre el otro. Donde se juntan tres o más sale un nudo (●). Dos cables que solo se cruzan no conectan.

## Cambiar lo dibujado

Elige un elemento con un clic, con `Tab` o llevando el cursor encima. Debajo de la paleta salen sus propiedades: nombre, valor con su unidad (`10 [Ω]`, `230∠30° [V]`), nombre de su tensión y de su corriente (con un [dato](#hallar-un-valor), si lo hay), ángulo y qué se escribe en el dibujo. `Enter`, cambiar de casilla o pulsar en el dibujo las aplican; `Esc` las deja como estaban.

| Con el ratón | Tecla | Qué hace |
|---|---|---|
| doble clic | `Enter` | ir a las propiedades |
| arrastrar por el centro | `m` | mover; los cables se estiran y nada se desconecta |
| arrastrar un extremo del elegido | `e` | cambiar su longitud y su ángulo; ese extremo se suelta de lo que tuviera |
| | `g` · `G` | girar 90° sobre su centro, o al revés |
| | `y` | reflejar de izquierda a derecha un símbolo de más de dos terminales, o un grupo |
| | `a` | girar a un ángulo exacto, sin cambiar la longitud |
| | `x` | invertir los extremos: cambia la polaridad de una fuente. En un transformador o unas bobinas acopladas, pasa el punto del secundario al otro lado |
| | `w` | abrir o cerrar un contacto, o cambiar de lado un conmutador |
| | `o` | pasar el nombre y el valor al otro lado, sin cambiar la polaridad |
| | `d` | duplicar: la copia sale encima, sigue al ratón y lleva nombres libres (R_1 → R_2) |
| | `Retroceso` | borrar |
| | `Ctrl+Z` · `Ctrl+Y` | deshacer · rehacer |
| rueda | `+` `-` · `f` | zoom · encajar el circuito entero en la pantalla |

Después de mover, girar, reflejar, alargar, duplicar o poner un cable, Sextant compara las conexiones con las de antes. Si el cambio soltara o uniera algo que no toca, no se hace, y abajo pone qué elementos son.

### Varios a la vez

`Espacio` pone en el grupo el elemento elegido, o lo quita; `Ctrl+A` los elige todos, y arrastrar desde un hueco elige los que queden enteros dentro del recuadro. `m`, `g`, `y`, `d`, `o` y `Retroceso` actúan sobre todo el grupo y cuentan como un solo paso para deshacer. Un grupo gira alrededor de su centro, así que con cuatro giros vuelve a su sitio. `Esc` lo suelta.

## Elementos

| Grupo | Elementos |
|---|---|
| Conexiones | cable, nudo, terminal, cuatro tierras (tierra, de señal, masa del chasis y de protección) y alimentaciones Vcc y Vee |
| Pasivos | resistencia, impedancia, condensador, bobina, resistencia variable, potenciómetro, termistor, fotorresistencia (LDR), varistor, condensador electrolítico, condensador variable, bobina variable, bobinas acopladas y transformador |
| Fuentes | de tensión y de corriente, continuas y alternas, batería, generador y las cuatro fuentes dependientes |
| Interruptores | interruptor, pulsador, contacto normalmente abierto (NA), normalmente cerrado (NC), conmutador y fusible |
| Medida | amperímetro, voltímetro, óhmetro y vatímetro |
| Lámparas y motores | lámpara y motor |
| Semiconductores | diodo, LED, zener, Schottky, fotodiodo, tiristor, triac, transistores NPN y PNP, MOSFET y JFET de canal N y P, IGBT y amplificador operacional |

Algunos guardan más datos, que se cambian en sus propiedades:

- **Zener y transistores bipolares**: la tensión del zener (`5.1 [V]`) y la β del transistor.
- **Contactos y conmutador**: su estado, que se ve en el dibujo.
- **Potenciómetro**: la posición del cursor, de 0 a 100 % desde el terminal A.
- **Transformador**: la relación, como `10:1`, y el lado de cada punto de polaridad.
- **Bobinas acopladas**: M en el valor, la inductancia de cada bobina y el lado de cada punto. M no puede ser mayor que √(L₁·L₂).
- **Fuentes dependientes**: la ganancia y, en «Depende de», el nombre de la tensión o de la corriente que las controla, que tiene que llevar algún elemento: `U_1`, `I_b`. Si allí cambia de nombre, la fuente lo sigue.

Todas las tierras son el mismo nudo, aunque no las una ningún cable. También las alimentaciones con el mismo nombre: dos `V_CC` están conectadas.

Los semiconductores solo se dibujan. En los de tipo P, el emisor o la fuente queda arriba.

## Resolver

`Ctrl+R` resuelve el circuito, en continua o en alterna con fasores en valor eficaz. Necesita una tierra, que es el nudo 0. Para probarlo, abre [`thevenin.sxc`](https://github.com/Dacongan/sextant/blob/main/examples/thevenin.sxc), una fuente de 12 V y tres resistencias que alimentan la carga `R_L`:

```console
sextant examples/thevenin.sxc
```

Pulsa `Ctrl+R`:

```text
TENSIONES DE LOS NUDOS

V(0)  0 V    la tierra
V(1)  12 V   V₁, R₁
V(2)  4.5 V  R₁, R₂, R₃
V(3)  4 V    R₃, R_L
```

Después van la tensión, la corriente y la potencia de cada elemento, si la absorbe o la cede, y el balance de potencias. En alterna, cada valor sale en binómica y en polar, con S, P y Q. Así queda el circuito de la captura de arriba:

<img src="capturas/circuitos-resultados.svg" alt="Resultados del mismo circuito: a la izquierda, la tensión de cada elemento sobre el dibujo; a la derecha, las tensiones de los nudos y la tensión, la corriente y la potencia de cada elemento" width="100%">

| Tecla | Qué hace |
|---|---|
| `p` | pasar de los resultados a los pasos: corrientes de cada nudo, ecuaciones de las fuentes de tensión, matriz y solución |
| `d` | escribir sobre el dibujo los números de los nudos, las tensiones o las corrientes |
| `t` | hallar el [equivalente de Thévenin y de Norton](#thévenin-y-norton) |
| `n` | ver la otra solución, si hay una [incógnita](#hallar-un-valor) con dos |
| `h` | enviar los datos y las ecuaciones [a la Hoja](#a-la-hoja) |
| `Ctrl+E` | guardar el circuito, los resultados y los pasos en un `.tex` |
| `f` | cambiar la frecuencia |
| `Esc` | volver al editor |

Sobre el dibujo, la flecha de una tensión va del + al −. En continua, las flechas van en el sentido de verdad y el valor sale sin signo. Lo que no cabe se deja sin escribir, y abajo pone cuántos son.

**Frecuencia**: `f [Hz]` y `ω [rad/s]` van en casillas distintas; al escribir una, la otra se calcula sola. Hay una para todo el circuito y se guarda con él.

**En continua**, la bobina es un cortocircuito y el condensador, un circuito abierto. Los contactos cerrados, el fusible y el amperímetro son fuentes de 0 V, y por el voltímetro no pasa corriente. Continua y alterna no se pueden mezclar.

Si el circuito no tiene una solución única (un nudo suelto, dos fuentes de tensión distintas en paralelo…), no salen números: dice qué nudo o qué elementos lo causan. La fila «Resolución» de las propiedades dice qué elementos se resuelven. El varistor, el óhmetro, el motor y los semiconductores solo se dibujan.

### Thévenin y Norton

En los resultados, pulsa `t` y escribe la carga (`R_L`) o dos nudos (`3, 0`; el primero es el +). Si en el editor tenías un elemento elegido, ya sale puesto. En el ejemplo:

```text
V_th =  6 V
I_N =   1.5 A
R_th =  4 Ω
```

La carga se quita y cada paso se enseña: el circuito sin ella, la tensión en vacío, la impedancia con las fuentes independientes a 0 y una de prueba de 1 A, y los dos equivalentes dibujados. Al final se comprueba que la carga recibe lo mismo que en el circuito entero.

A veces solo existe uno: si la impedancia es infinita no hay Thévenin, y si es 0 no hay Norton. Tampoco se puede quitar un elemento cuya tensión o corriente controle una fuente dependiente.

### Hallar un valor

Escribe `?` como valor del elemento que buscas y un dato junto al nombre de una tensión o de una corriente, en sus propiedades: `U_R = 12 [V]`. Uno de cada por circuito. En `thevenin.sxc`, pon `?` en `R_L` e `I_L = 0.75 [A]` en su corriente: sale `R_L = 4 Ω`.

En alterna, un dato sin ángulo es el módulo (valor eficaz), y puede haber dos soluciones: salen las dos. Con ángulo (`12∠30° [V]`) es el fasor entero, y hace falta así para hallar una impedancia o una fuente. Para una R, una L o una C, el ángulo sobra: se comprueba con la precisión de las cifras que has escrito, y se enseña la diferencia.

Las soluciones negativas se descartan, y lo dice.

Si el dato casi no depende del valor buscado, su redondeo admite valores muy distintos. Entonces dice cuáles y que el dato no basta: escríbelo con más cifras o mide otra cosa.

### A la Hoja

`h` añade al final de la Hoja los datos, las impedancias y las ecuaciones de los nudos. Allí puedes cambiar un dato y volver a resolver con `Ctrl+R`. Si un nombre ya está cogido, el nuevo lleva un número: `R_1_2`. Con una incógnita que tiene dos soluciones se envía la que estés viendo, y la otra queda escrita en un comentario.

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
