# Dudas frecuentes

Los mensajes de error van tal como salen en Sextant, para que los encuentres con el buscador.

## Instalar y abrir

### La terminal no encuentra `sextant`

pipx instala el programa en una carpeta que tu terminal aún no conoce. Ejecuta esto, **cierra la terminal y ábrela otra vez**:

```console
pipx ensurepath
```

Si tampoco encuentra `pipx`, instálalo como dice [su página](https://pipx.pypa.io).

### ¿Cómo lo uso en Windows?

Igual que en los demás sistemas. Mejor desde **Windows Terminal** que desde la consola antigua, que dibuja peor las líneas y los símbolos. Las rutas se escriben tal cual: `file='C:\Users\yo\grafica.pdf'`.

### En mi Mac, las teclas no hacen nada

`Ctrl` es la tecla **`control`**, no `cmd`. Ninguna acción necesita las teclas F1 a F12.

### Se ve apretado o faltan cosas

Agranda la ventana: con 120 columnas y 36 filas se ve todo a la vez. Ver [Tamaño de la terminal](interfaz.md#tamaño-de-la-terminal).

### ¿Cómo cambio el idioma?

`Ctrl+P` → *Idioma*, y vuelve a abrir Sextant. Tus hojas valen en los dos idiomas.

## Errores al escribir

### «Sintaxis no válida»

Casi siempre es una de estas:

| Has escrito | Escribe | Por qué |
|---|---|---|
| `P = 10 bar` | `P = 10 [bar]` | las unidades van entre corchetes |
| `Z = 3+4i` | `Z = 3+4j` | la unidad imaginaria es `j` |
| `E = 2m` | `E = 2*m` | el producto se escribe siempre |

### «La coma separa datos: los decimales llevan punto (1.5)»

Escribe `2.5`, no `2,5`. En los archivos CSV con `;` o tabulador sí vale la coma decimal.

### «Nombre desconocido: …»

- Esa variable se define **más abajo**. Al escribir, la Hoja calcula de arriba abajo; con `Ctrl+R`, el orden da igual.
- O está mal escrita: `Q` y `q` son distintas.
- O es una unidad que no existe: `[kgs]` es `[kg]`.

### «Las unidades no cuadran: bar frente a m»

Estás sumando o igualando magnitudes distintas. Casi siempre hay una unidad mal puesta o falta un término en la fórmula.

### «No se puede pasar N/m a mm»

El corchete del final pasa a esa unidad toda la línea, **salvo que haya ya otro corchete**: entonces solo vale para lo que tiene delante. En `d = 3.5 [N]/k [mm]`, el `[mm]` es de `k`. Guarda antes el dato:

```sx-sheet
k = 82 [N/m]
F = 3.5 [N]
d = F/k [mm]                        // 42.683 mm
```

### «Da exactamente dos propiedades, por ejemplo P=10 y T=300»

Un estado queda fijado con dos propiedades. En un cambio de fase, P y T no bastan, porque van unidas: da P y `x`, o T y `x`.

## Unidades y temperaturas

### ¿`[C]` o `[K]`?

`[C]` es una **temperatura**: `T1 = 20 [C]`. Un **salto** de temperatura va en `[K]`: `dT = 60 [K]`. Si sumas dos temperaturas en °C, sale «Con °C o °F esa cuenta es ambigua».

### Resto dos temperaturas y la unidad del resultado es rara

`T2 - T1` sale en Δ°C, y al multiplicar se queda sin simplificar. Pasa el salto a kelvin:

```sx-sheet
T1 = 20 [C]
T2 = 80 [C]
dT = T2 - T1 [K]                    // 60 K
q = 4.18 [kJ/kg·K]*dT               // 250.8 kJ/kg
```

### ¿Por qué `sin(30)` da −0.988?

Porque `sin`, `cos` y `tan` trabajan en radianes, como en cualquier lenguaje. Ponle la unidad:

```sx-sheet
sin(30 [deg])                       // 0.5
acos(0.8) [deg]                     // 36.87 deg
```

`rect` y `pol`, en cambio, van en grados.

### `[F]` no es Fahrenheit

`[F]` es faradio. Fahrenheit es `[ºF]`.

## Resolver ecuaciones

### Quiero despejar una incógnita

Si es la única de la línea, la Hoja la despeja sola. Si hay varias ecuaciones, `Ctrl+R`.

### No encuentra la solución

- Da un **valor inicial** cercano: `T2 ~ 300 [C]`.
- Ponle **límites**: `0 <= x2 <= 1`.
- Mira si sobran o faltan ecuaciones: lo dice el mensaje.

### Hay dos soluciones y sale la otra

El resolvedor da la más cercana al valor inicial. Cámbialo con `~` o deja fuera la que no quieres con un límite.

## Resultados

### Mi libro da un número algo distinto

- **Entalpías y entropías**: cada tabla elige su cero. Compara diferencias, no valores sueltos, o cambia la [referencia](termodinamica.md#referencia-de-entalpía-y-entropía).
- **Gases ideales**: el libro puede usar un cp constante, y [`gas_ideal`](termodinamica.md#gas-ideal) lo toma variable.
- **Perfiles IPN y UPN**: sus alas son inclinadas, y con medidas nominales el resultado sale [por encima](resistencia.md#tus-perfiles).

### ¿De dónde salen los números?

Las cuentas las hacen librerías conocidas (CoolProp, SymPy, SciPy), y los valores de termodinámica están [comparados con el NIST](validacion.md). Cada dato de materiales lleva su [fuente](materiales.md).

### ¿Cómo veo los pasos?

Pon el cursor en la línea: los pasos salen debajo, en los métodos numéricos, `gauss`, `laplace`, las vigas, las secciones y los circuitos.

## Archivos

### Se ha cerrado sin guardar

Ábrelo otra vez. Si Sextant se cerró de golpe, ofrece recuperar la hoja, porque guarda una copia mientras escribes.

### ¿Puedo abrir un `.sx` con otro programa?

Sí, es texto normal. Puedes verlo, compararlo y guardarlo en Git.

### No está aquí

Pregunta en [GitHub](https://github.com/Dacongan/sextant/issues). Pega la línea que falla y el mensaje.
