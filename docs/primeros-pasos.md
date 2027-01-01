# Primeros pasos

De no tener nada a tu primera hoja de cálculo, en unos 10 minutos. Solo necesitas una terminal.

## 1. Instala Sextant

Con [Python 3.11 o posterior](https://www.python.org/downloads/) y [pipx](https://pipx.pypa.io):

```console
pipx install sextant-eng
```

Comprueba que funciona:

```console
$ sextant calc "2+2"
4
```

Si la terminal no encuentra `sextant`, mira [Dudas frecuentes](dudas.md#la-terminal-no-encuentra-sextant).

## 2. Abre la Hoja

Escribe `sextant`. Se abre la **Hoja**: escribes a la izquierda, y el resultado de cada línea sale a la derecha.

Empieza con esto: cuánta energía hace falta para calentar 2 kg de agua 60 grados.

$$Q = m\,c_p\,\Delta T$$

```sx
"Calentar agua"
m = 2 [kg]                // 2 kg
cp = 4.18 [kJ/kg·K]       // 4.18 kJ/kg·K
dT = 60 [K]               // 60 K
Q = m*cp*dT               // 501.6 kJ
```

Lo que va detrás de `//` es lo que verás a la derecha. Es un comentario: puedes copiar el bloque entero y pegarlo.

Ya has usado las tres reglas que más importan:

- **Las unidades van siempre entre corchetes**: `2 [kg]`. Por eso `m` puede ser una variable y no un metro.
- **Un salto de temperatura va en `[K]`**. `[C]` es para una temperatura: `T1 = 20 [C]`.
- **Los comentarios van entre comillas dobles** o detrás de `//`.

## 3. Cambia de unidad

Pon la unidad que quieras detrás de una variable. ¿Y cuánto tarda un hervidor de 1500 W?

```sx
Q [kWh]                   // 0.13933 kWh
P = 1500 [W]              // 1500 W
t = Q/P [min]             // 5.5733 min
```

Un corchete al final de la línea pasa a esa unidad todo el resultado. Si no cuadra, Sextant lo dice: prueba con `t = Q/P [m]`.

Ahora cambia `2 [kg]` por `3 [kg]`. Las líneas que dependen de `m` se recalculan solas.

<img src="capturas/primeros-pasos.svg" alt="La Hoja con las líneas de este ejemplo a la izquierda y el resultado de cada una a la derecha" width="100%">

## 4. Resuelve al revés

Quieres que tarde 4 minutos: ¿qué potencia hace falta? No despejes nada. Escribe la ecuación como la sabes y pulsa **`Ctrl+R`**:

```sx-solve
m = 2 [kg]
cp = 4.18 [kJ/kg·K]
dT = 60 [K]
Q = m*cp*dT
t = 4 [min]
Q = P*t
P [kW]                    // 2.09 kW
```

Con `Ctrl+R`, las líneas con `=` son ecuaciones y pueden ir **en cualquier orden**. Sextant busca las incógnitas, y avisa si sobran o faltan ecuaciones.

## 5. Añade la incertidumbre

Si un dato es una medida, ponle su `±` (o `+/-`, si no lo tienes en el teclado):

```sx-sheet
m = 2 ± 0.05 [kg]
cp = 4.18 [kJ/kg·K]
dT = 60 ± 1 [K]
Q = m*cp*dT               // 500 ± 20 kJ
```

El resultado sale ya redondeado. Con el cursor en la línea de `Q`, abajo ves cuánto aporta cada dato.

## 6. Encuentra una función

No hace falta saberse los nombres:

- **`Ctrl+F`** abre el menú de funciones. Eliges una, rellenas las casillas y `Enter` la escribe en la Hoja.
- **`Tab`** completa un nombre a medias: `ajuste_l` + `Tab`.
- **`Ctrl+P`** abre las herramientas con pantalla propia: Termodinámica, Psicrometría, Circuitos, Estructuras, Materiales…

Prueba con la entalpía del vapor a 10 bar y 300 °C: `Ctrl+F`, *Termodinámica*, `estado`. También puedes escribirla:

```sx-sheet
h1 = estado('Water', P=10 [bar], T=300 [C]).h     // 3051.6 kJ/kg
```

## 7. Guarda y exporta

| Tecla | Qué hace |
|---|---|
| `Ctrl+S` | guarda la hoja en un archivo `.sx` |
| `Ctrl+O` | abre otra |
| `Ctrl+L` | la exporta a LaTeX, con sus fórmulas |
| `Ctrl+Q` | sale; si hay cambios sin guardar, pregunta |

En un Mac, `Ctrl` es la tecla `control`, no `cmd`.

## Y ahora

- Sigue un [tutorial](tutoriales.md) de tu asignatura: cada uno resuelve un problema entero.
- Ten a mano la [chuleta](chuleta.md).
- Si algo no sale, mira las [dudas frecuentes](dudas.md).
