# Sextant

Calculadora de ingeniería para la terminal. Sirve para cálculos pesados y consultas rápidas en clase: resolver ecuaciones, operar con complejos y fasores y obtener valores sin salir de la terminal.

Tiene dos modos:

- **Interfaz (TUI)**: `sextant` abre una app con pestañas (Calc, Complejos, Sistemas, Termo, Psicro…).
- **Modo rápido (CLI)**: `sextant calc "<expresión>"` da el resultado al momento.

`sx` es un alias corto de `sextant`.

## Instalación

Necesitas Python 3.11 o posterior y [pipx](https://pipx.pypa.io):

```
pipx install git+https://github.com/Dacongan/sextant
```

## Uso

```
sextant                              # abre la interfaz en la pestaña Calc
sextant calc "(3+4j)*(2-1j)"         # 10 + 5j  =  11.180 ∠ 26.57°
sx calc "solve(x^2-2, x)"            # [-√2, √2]  ≈ [-1.4142, 1.4142]
sextant thermo agua P=10bar T=300C   # tabla de propiedades del estado
sextant thermo                       # abre la interfaz en la pestaña Termo
sextant psychro T=25 HR=50           # aire húmedo (sin datos: pestaña Psicro)
sextant --help                       # ayuda con ejemplos
```

En la interfaz:

- **Calc**: escribe una expresión y pulsa Enter. Con ↑ y ↓ recuperas las anteriores.
- **Complejos** y **Sistemas**: un formulario por función. Cada casilla acepta lo mismo que Calc (`3+4j`, `rect(10, -30)`, `ans`, variables…). Si una casilla pide varios valores, se separan con comas: `10, 20, 5j`.
- **Termo**: ver [Termodinámica](#termodinámica).
- **Psicro**: ver [Psicrometría](#psicrometría).
- Las variables y `ans` se comparten entre todas las pestañas.

Todo se puede hacer con el teclado (el ratón también funciona):

| Tecla | Acción |
|---|---|
| `Enter` | calcula |
| `Tab` / `Shift+Tab` | pasa a la casilla siguiente o anterior |
| `↑` / `↓` (en Calc) | recupera expresiones anteriores |
| `Esc` | va a la barra de pestañas |
| `←` / `→` o `1`–`8` (en la barra) | cambia de pestaña |
| `Enter` o `↓` (en la barra) | entra en la pestaña |
| `Ctrl+Q` | sale de la app |

## Chuleta de Calc

| Escribe | Resultado |
|---|---|
| `2^3` o `2**3` | `8` (`^` es potencia) |
| `3+4j` o `3+4*j` | número complejo |
| `sqrt(-4)` | `2j  =  2.0000 ∠ 90.00°` |
| `a = 5` y luego `a*2` | `10` (las variables duran toda la sesión) |
| `ans*2` | usa el resultado anterior |
| `pol(3+4j)` | `(5, 53.13)`: módulo y ángulo en grados |
| `rect(10, -30)` | `8.6603 - 5j  =  10.000 ∠ -30.00°` |
| `par(10, 10, 5j)` | impedancias en paralelo |
| `power(V, I)` | potencia compleja S = V·I* (fasores eficaces) |
| `roots(-8, 3)` | las 3 raíces cúbicas de -8 |
| `linear([[2,1],[1,-1]], [3,0])` | sistema lineal A·x = b → `[1, 1]` |
| `solve([x+y-3, x-y-1], [x, y])` | `{x: 2, y: 1}` |
| `nsolve(cos(x)-x, x, 1)` | solución numérica desde x = 1 |
| `diff(sin(x)*x, x)`, `integrate(x^2, x)` | derivadas e integrales simbólicas |

Funciones: `sqrt exp log ln log10 sin cos tan asin acos atan sinh cosh tanh abs degrees radians`. Constantes: `pi e j`. Símbolos: `x y z t s`.

Los ángulos de `pol` y `rect` van en **grados**. `sin`, `cos`, etc. trabajan en **radianes**, como siempre (por ejemplo, `sin(radians(30))`).

### Modo rápido y modo simbólico

Sextant elige el modo según lo que escribas:

- **Rápido** (por defecto): opera con números y da resultados decimales, también complejos. No carga SymPy, así que responde al instante.
  `sqrt(8)` → `2.8284`
- **Simbólico**: se activa cuando la expresión usa `x y z t s` (salvo que ya tengas una variable con ese nombre, como `z = 3+4j`), `solve`, `diff`, `integrate`, `Rational`… o una variable que ya guarda un resultado simbólico. Da el resultado exacto y su aproximación.
  `sqrt(8)*x` → `2⋅√2⋅x`
  `solve(x^2-8, x)` → `[-2⋅√2, 2⋅√2]` y `≈ [-2.8284, 2.8284]`

Para obtener un resultado exacto sin incógnitas, usa `Rational`: `sqrt(Rational(8))` → `2⋅√2  ≈ 2.8284`.

## Termodinámica

Propiedades de fluidos calculadas con [CoolProp](http://www.coolprop.org): agua (IAPWS-95), refrigerantes puros (R134a, R32, R1234yf, R744, amoniaco, propano…), mezclas (R404A, R407C, R410A, R454B, R513A…) y gases como el aire o el nitrógeno. `sextant thermo --lista` muestra todos.

```
sextant thermo agua P=10bar T=300C       # estado con dos propiedades
sextant thermo agua P=10                 # con una sola: saturación (columnas f, g y fg)
sextant thermo R134a P=2bar x=1          # vapor saturado
sextant thermo R454B P=5                 # mezcla: T de burbuja, de rocío y deslizamiento
sextant thermo R134a T=0 x=0 --ref IIR   # otra referencia de entalpía
```

Tablas como las de Çengel, con el rango y el paso que quieras (máximo 200 filas):

```
sextant table agua satT 0 100 10                    # saturación por temperatura (A-4)
sextant table agua satP 1 10 1                      # saturación por presión (A-5)
sextant table agua sobrecalentado 200 600 50 P=10   # vapor sobrecalentado (A-6)
sextant table agua liquido 20 260 20 P=5MPa         # líquido comprimido (A-7)
sextant tabla R134a satT -40 40 5                   # cualquier fluido (alias: tabla)
```

La fila «sat» es la de saturación a esa presión. En las mezclas con deslizamiento salen dos columnas, burbuja (f) y rocío (g), para la T o la P.

- Propiedades que se pueden dar: `T P h s u v rho x` (dos para un estado, una para la saturación). El par T-u no se admite.
- Sin unidad: T en °C, P en bar, h y u en kJ/kg, s en kJ/kg·K y v en m³/kg. Con unidad: `P=1MPa`, `T=573K`, `T=212F`, `s=7.12kJ/kg·K`. `C` y `F` son grados.
- Cada tabla dice la referencia de entalpía y entropía. Los refrigerantes usan **ASHRAE** (h = 0 y s = 0 en el líquido saturado a −40 °C, como Çengel); se puede cambiar a IIR o NBP. El agua usa siempre la de IAPWS.
- Las mezclas sin modelo propio en CoolProp salen marcadas como «aproximado (reglas de mezcla)».

En la pestaña **Termo**: escribe el fluido y las propiedades (`P=10 bar`, `T=300 C`) y pulsa Enter. El diagrama (T-s, p-h, P-v o h-s) marca el estado en ámbar con su isobara o isoterma, y los anteriores del mismo fluido con su número. **Enter sobre una celda** de la tabla envía ese valor a Calc (`h1`, `hf2`, `sfg3`…) y cada estado queda como `e1`, `e2`…

En Calc:

| Escribe | Resultado |
|---|---|
| `agua(P=10, T=300)` | tabla del estado |
| `h1 = agua(P=10, T=300).h` | `3051.6 kJ/kg` |
| `sat(P=10)` | saturación del agua a 10 bar |
| `sat("R134a", T=-10).vapor.h` | entalpía del vapor saturado |
| `estado("R410A", P=10, T=40)` | cualquier fluido |
| `h1 - sat(P=10).liquid.h` | `2289.1 kJ/kg` (las unidades se arrastran) |
| `tabla("agua", "satT", 0, 100, 10)` | tabla de saturación |
| `ans.hg[3]` | un valor de la tabla anterior (columna `hg`, cuarta fila) |

## Psicrometría

Aire húmedo con CoolProp (modelo de gas real, también bajo cero):

```
sextant psychro T=25 HR=50               # a 1 atm
sextant psychro T=30 Twb=22              # con la temperatura húmeda
sextant psychro T=25 HR=50 altitud=1500  # a 1500 m (atmósfera estándar)
sextant psicro T=20 W=8g/kg P=95kPa      # alias en español
```

- Datos: `T` (seca), `Twb` (húmeda), `Tdp` (rocío), `HR` (%), `W` (kg/kg de aire seco), `h` (kJ/kg a.s.) y `v` (m³/kg a.s.). Dos cualesquiera, salvo Twb con h o con v, y h con v.
- Sin unidad: T en °C y P en kPa. Sin presión ni altitud, 1 atm.

En la pestaña **Psicro**, cada estado se dibuja en el diagrama psicrométrico (T frente a W) y se une al anterior; a la derecha sale el balance del proceso por kg de aire seco (q sensible, latente y total, ΔW y SHF). Cada estado queda en Calc como `a1`, `a2`…

Procesos en Calc. El caudal sin unidad es kg/s de aire seco; con unidad puede ser volumétrico a la entrada (`"10 m^3/min"`):

| Escribe | Calcula |
|---|---|
| `a = aire(T=30, HR=80)` | estado del aire húmedo |
| `proceso(a, aire(T=14, HR=100), "10 m^3/min")` | balance entre dos estados (Q, agua condensada, SHF) |
| `sensible(a, 1, 40)` | calentamiento o enfriamiento sensible hasta 40 °C |
| `bateria(a, 1, 10, 0.1)` | batería de frío: ADP 10 °C, factor de bypass 0.1 |
| `humidificar(a, 1, HR=60)` | humidificación con vapor |
| `evaporativo(a, 1, efficiency=0.8)` | enfriamiento evaporativo |
| `mezcla(a, 1, aire(T=14, HR=100), 2)` | mezcla adiabática de dos corrientes |
| `impulsion(aire(T=24, HR=50), 10, 3, 14)` | aire de impulsión a 14 °C para 10 kW sensibles y 3 kW latentes |
| `altitud(1500)` | presión atmosférica a 1500 m |

## Desarrollo

```
git clone https://github.com/Dacongan/sextant
cd sextant
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

Para añadir un módulo, mira [CONTRIBUTING.md](CONTRIBUTING.md).

## Licencia

MIT. Hecho por David Conesa Pagán ([@Dacongan](https://github.com/Dacongan)).
