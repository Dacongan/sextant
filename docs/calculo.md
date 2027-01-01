# Cálculo y sistemas

## Sistemas

| Escribe | Resultado |
|---|---|
| `linear([[2,1],[1,-1]], [3,0])` | `[1, 1]` (sistema A·x = b; admite complejos) |
| `solve([x+y-3, x-y-1], [x, y])` | `{x: 2, y: 1}` |
| `nsolve(cos(x)-x, x, 1)` | solución numérica desde x = 1 |

### Matrices

!!! formula "En fórmulas"

    `gauss` lleva la matriz ampliada a su forma escalonada reducida. Si $A$ es invertible:

    $$\left[\,A \mid b\,\right] \;\longrightarrow\; \left[\,I \mid x\,\right] \qquad x = A^{-1}\,b$$

    `autovalores` resuelve $\det(A - \lambda I) = 0$ y da los vectores con $A\,v = \lambda\,v$.

Las matrices se escriben como en MATLAB: `;` separa filas y un espacio o una coma separan elementos.

| Escribe | Resultado |
|---|---|
| `A = [2 1 -1; -3 -1 2; -2 1 2]` | matriz 3×3, con fracciones exactas |
| `gauss(A, [8; -11; -3])` | `x = (2, 3, -1)`: operaciones de filas paso a paso hasta la forma escalonada reducida, rangos (Rouché-Frobenius) y comparación con NumPy |
| `gauss(A)` | solo la forma escalonada reducida |
| `det(A)`, `inv(A)`, `rango(A)` | determinante, inversa y rango |
| `autovalores([2 1; 1 2])` | tabla de autovalores, multiplicidad y autovectores |
| `A*B`, `A.T`, `A[0, 1]` | producto de matrices, traspuesta y elemento (los índices empiezan en 0) |

- `[1 -2]` son dos elementos y `[1 - 2]` uno, como en MATLAB. Un corchete solo con comas (`[1, 2, 3]`) sigue siendo una lista.
- La unidad va detrás de la matriz y es la misma para todos los elementos: `F = [10; 20] [kN]` o `F [kN] = [10; 20]`. Con `K = [2 1; 1 3] [kN/m]`, `K**-1*F` sale en m, `F [N]` cambia de unidad y `F[0]` es 10 kN. Detrás de una lista (`[1, 2] [m]`), la unidad se pone a cada elemento.
- Con `F = [10; 20] [kN]` y esa `K`, `linear(K, F)` y `gauss(K, F)` dan x en m, `inv(K)` sale en m/kN, `det(K)` en kN²/m² y `autovalores(K)` en kN/m. Los pasos de `gauss` van solo con los números; debajo de la matriz se dice en qué unidad está cada cosa.
- `K.inv()`, `K.det()`, `K.pinv()`, `K.adjugate()`, `K.norm()`, `K.row(0)`, `K.col(0)` y `K.H` también conservan la unidad. Los demás métodos de SymPy (`K.eigenvals()`, `K.cofactor(0, 0)`, `K.applyfunc(...)`, `K.LUdecomposition()`…) dan solo los números; para los autovalores, usa `autovalores(K)`. Las matrices de temperaturas van en K, no en °C.
- Si el sistema es indeterminado, `gauss` da la solución general con parámetros t₁, t₂…; si es incompatible, lo dice.

## Cálculo

!!! formula "Integración numérica"

    Con $n$ intervalos de paso $h = (b - a)/n$:

    $$\text{Trapecios:}\quad \int_a^b f\,\mathrm{d}x \approx \frac{h}{2}\left(f_0 + 2f_1 + 2f_2 + \dots + 2f_{n-1} + f_n\right)$$

    $$\text{Simpson 1/3, }n\text{ par:}\quad \int_a^b f\,\mathrm{d}x \approx \frac{h}{3}\left(f_0 + 4f_1 + 2f_2 + 4f_3 + \dots + 4f_{n-1} + f_n\right)$$

    $$\text{Simpson 3/8, }n\text{ múltiplo de 3:}\quad \int_a^b f\,\mathrm{d}x \approx \frac{3h}{8}\left(f_0 + 3f_1 + 3f_2 + 2f_3 + \dots + 3f_{n-1} + f_n\right)$$

| Escribe | Resultado |
|---|---|
| `diff(sin(x)*x, x)` | `x⋅cos(x) + sin(x)` |
| `integrate(x^2*exp(-x), (x, 0, oo))` | `2` |
| `primitiva(1/x)` | `log(x)` |
| `derivada(x^3, n=2)` | `6⋅x` |
| `limite(sin(x)/x, 0)` | `1` (`side="+"` o `"-"` para los laterales) |
| `integral(exp(-x), 0, inf)` | `1` (si no hay primitiva, la calcula con `quad` y avisa) |
| `trapecios(x^2, 0, 1, n=4)` | la tabla xᵢ, f(xᵢ), multiplicador y producto, comparada con `quad` |
| `simpson([1, 2, 3], h=0.5)` | Simpson 1/3 con valores tabulados (`simpson38` para el 3/8) |

Vale `inf` como extremo de una integral, igual que `oo`.

## EDOs

!!! formula "Los métodos, para y′ = f(x, y)"

    | | |
    |---|---|
    | Euler explícito | $y_{n+1} = y_n + h\,f(x_n, y_n)$ |
    | Euler implícito | $y_{n+1} = y_n + h\,f(x_{n+1}, y_{n+1})$ |
    | Heun | $y_{n+1} = y_n + \tfrac{h}{2}(k_1 + k_2)$, con $k_1 = f(x_n, y_n)$ y $k_2 = f(x_n + h,\; y_n + h\,k_1)$ |
    | Punto medio | $y_{n+1} = y_n + h\,f\!\left(x_n + \tfrac{h}{2},\; y_n + \tfrac{h}{2}k_1\right)$ |
    | RK4 | $y_{n+1} = y_n + \tfrac{h}{6}(k_1 + 2k_2 + 2k_3 + k_4)$ |

    En RK4:

    $$\begin{aligned} k_1 &= f(x_n,\; y_n) & k_2 &= f\!\left(x_n + \tfrac{h}{2},\; y_n + \tfrac{h}{2}k_1\right) \\ k_3 &= f\!\left(x_n + \tfrac{h}{2},\; y_n + \tfrac{h}{2}k_2\right) & k_4 &= f(x_n + h,\; y_n + h\,k_3) \end{aligned}$$

| Escribe | Resultado |
|---|---|
| `edo("y'' + 4*y = 0", "y(0)=1, y'(0)=0")` | `y(x) = cos(2⋅x)` |
| `rk4(x + y, 0, 1, 0.1, 0.5)` | y' = x + y con y(0) = 1, paso 0.1 hasta x = 0.5: tabla con k₁…k₄ y error |
| `rk4_sis("y' = z, z' = -4*y", 0, [1, 0], 0.1, 1)` | sistema de EDOs: tabla con los k de cada incógnita en cada paso |
| `rk4_sis("y'' + 4*y = 0", 0, [1, 0], 0.1, 1)` | la pasa a sistema (y1 = y, y2 = y') y la resuelve igual |

Los métodos de EDOs tienen todos la misma forma, `método(f, x0, y0, h, xf)`: `euler` (o `euler_exp`), `euler_imp`, `heun`, `rk2` (o `punto_medio`) y `rk4`. Para sistemas, `método("ecuaciones", x0, [y0, …], h, xf)`: `euler_sis`, `euler_imp_sis` y `rk4_sis`. Las ecuaciones van entre comillas, separadas por comas; la solución exacta solo se busca si el sistema es lineal de coeficientes constantes.

## Laplace

!!! formula "En fórmulas"

    $$F(s) = \mathcal{L}\{f(t)\} = \int_0^\infty f(t)\,e^{-st}\,\mathrm{d}t$$

    $$\mathcal{L}\{e^{at}f(t)\} = F(s - a) \qquad \mathcal{L}\{f(t - a)\,u(t - a)\} = e^{-as}F(s)$$

| Escribe | Resultado |
|---|---|
| `F = laplace(exp(-2*t)*sin(3*t))` | `F(s) = 3/(s² + 4·s + 13)`, con la propiedad que se aplica a cada sumando y dónde converge |
| `f = laplace_inversa((s + 3)/((s + 1)*(s + 2)^2))` | `f(t) = -t·exp(-2·t) + 2·exp(-t) - 2·exp(-2·t)`, con sus fracciones simples |
| `laplace("(t - 1)*u(t - 1) + 3*delta(t)")` | entre comillas valen el escalón `u` y el impulso `delta` |
| `laplace("exp(-a*t)*cos(w*t)")` | entre comillas valen también parámetros con letra; se suponen positivos |
| `laplace_inversa("exp(-2*s)/(s^2 + 1)")` | con un retardo: `sin(t - 2)·u(t - 2)` |

- `F.F` y `f.f` son la función, para seguir con ella: `laplace_inversa(F.F/s)`, `plot(f.f, (t, 0, 5))`.
- La función es de `t`, y su transformada, de `s`. Van sin unidades.
- La inversa admite cocientes de polinomios, también con retardos. Antes de enseñarla se comprueba que su transformada vuelve a dar F(s).
- Si el denominador no tiene raíces exactas, se hallan con decimales.
- En LaTeX salen también los pasos.
