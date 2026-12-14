# Sextant

Calculadora de ingeniería para la terminal. Sirve para cálculos pesados y consultas rápidas en clase: resolver ecuaciones, operar con complejos y fasores y obtener valores sin salir de la terminal.

Tiene dos modos:

- **Interfaz (TUI)**: `sextant` abre una app con pestañas (Calc, Complejos, Sistemas…).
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
sextant --help                       # ayuda con ejemplos
```

En la interfaz:

- **Calc**: escribe una expresión y pulsa Enter. Con ↑ y ↓ recuperas las anteriores.
- **Complejos** y **Sistemas**: un formulario por función. Cada casilla acepta lo mismo que Calc (`3+4j`, `rect(10, -30)`, `ans`, variables…). Si una casilla pide varios valores, se separan con comas: `10, 20, 5j`.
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
- **Simbólico**: se activa cuando la expresión usa `x y z t s`, `solve`, `diff`, `integrate`, `Rational`… o una variable que ya guarda un resultado simbólico. Da el resultado exacto y su aproximación.
  `sqrt(8)*x` → `2⋅√2⋅x`
  `solve(x^2-8, x)` → `[-2⋅√2, 2⋅√2]` y `≈ [-2.8284, 2.8284]`

Para obtener un resultado exacto sin incógnitas, usa `Rational`: `sqrt(Rational(8))` → `2⋅√2  ≈ 2.8284`.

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

MIT.
