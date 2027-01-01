# Calculus and systems

## Systems

| Type | Result |
|---|---|
| `linear([[2,1],[1,-1]], [3,0])` | `[1, 1]` (system A·x = b; accepts complex numbers) |
| `solve([x+y-3, x-y-1], [x, y])` | `{x: 2, y: 1}` |
| `nsolve(cos(x)-x, x, 1)` | numerical solution starting from x = 1 |

### Matrices

!!! formula "In formulas"

    `gauss` takes the augmented matrix to its reduced row echelon form. If $A$ is invertible:

    $$\left[\,A \mid b\,\right] \;\longrightarrow\; \left[\,I \mid x\,\right] \qquad x = A^{-1}\,b$$

    `eigen` solves $\det(A - \lambda I) = 0$ and gives the vectors with $A\,v = \lambda\,v$.

Matrices are written as in MATLAB: `;` separates rows and a space or a comma separates elements.

| Type | Result |
|---|---|
| `A = [2 1 -1; -3 -1 2; -2 1 2]` | 3×3 matrix, with exact fractions |
| `gauss(A, [8; -11; -3])` | `x = (2, 3, -1)`: row operations step by step to the reduced row echelon form, ranks (Rouché-Capelli) and comparison with NumPy |
| `gauss(A)` | only the reduced row echelon form |
| `det(A)`, `inv(A)`, `rank(A)` | determinant, inverse and rank |
| `eigen([2 1; 1 2])` | table of eigenvalues, multiplicity and eigenvectors |
| `A*B`, `A.T`, `A[0, 1]` | matrix product, transpose and element (indices start at 0) |

- `[1 -2]` is two elements and `[1 - 2]` is one, as in MATLAB. A bracket with only commas (`[1, 2, 3]`) is still a list.
- The unit goes after the matrix and is the same for all elements: `F = [10; 20] [kN]` or `F [kN] = [10; 20]`. With `K = [2 1; 1 3] [kN/m]`, `K**-1*F` comes out in m, `F [N]` changes the unit and `F[0]` is 10 kN. After a list (`[1, 2] [m]`), the unit is given to each element.
- With `F = [10; 20] [kN]` and that `K`, `linear(K, F)` and `gauss(K, F)` give x in m, `inv(K)` comes out in m/kN, `det(K)` in kN²/m² and `eigen(K)` in kN/m. The steps of `gauss` use only the numbers; below the matrix it says which unit each thing is in.
- `K.inv()`, `K.det()`, `K.pinv()`, `K.adjugate()`, `K.norm()`, `K.row(0)`, `K.col(0)` and `K.H` also keep the unit. The other SymPy methods (`K.eigenvals()`, `K.cofactor(0, 0)`, `K.applyfunc(...)`, `K.LUdecomposition()`…) give only the numbers; for eigenvalues, use `eigen(K)`. Matrices of temperatures go in K, not in °C.
- If the system is underdetermined, `gauss` gives the general solution with parameters t₁, t₂…; if it is inconsistent, it says so.

## Calculus

!!! formula "Numerical integration"

    With $n$ intervals of step $h = (b - a)/n$:

    $$\text{Trapezoidal:}\quad \int_a^b f\,\mathrm{d}x \approx \frac{h}{2}\left(f_0 + 2f_1 + 2f_2 + \dots + 2f_{n-1} + f_n\right)$$

    $$\text{Simpson 1/3, }n\text{ even:}\quad \int_a^b f\,\mathrm{d}x \approx \frac{h}{3}\left(f_0 + 4f_1 + 2f_2 + 4f_3 + \dots + 4f_{n-1} + f_n\right)$$

    $$\text{Simpson 3/8, }n\text{ a multiple of 3:}\quad \int_a^b f\,\mathrm{d}x \approx \frac{3h}{8}\left(f_0 + 3f_1 + 3f_2 + 2f_3 + \dots + 3f_{n-1} + f_n\right)$$

| Type | Result |
|---|---|
| `diff(sin(x)*x, x)` | `x⋅cos(x) + sin(x)` |
| `integrate(x^2*exp(-x), (x, 0, oo))` | `2` |
| `antiderivative(1/x)` | `log(x)` |
| `derivative(x^3, n=2)` | `6⋅x` |
| `limit_at(sin(x)/x, 0)` | `1` (`side="+"` or `"-"` for one-sided limits) |
| `integral(exp(-x), 0, inf)` | `1` (if there is no antiderivative, it uses `quad` and tells you) |
| `trapezoid(x^2, 0, 1, n=4)` | the table xᵢ, f(xᵢ), multiplier and product, compared with `quad` |
| `simpson([1, 2, 3], h=0.5)` | Simpson 1/3 with tabulated values (`simpson38` for 3/8) |

`inf` works as an integration limit, the same as `oo`.

## ODEs

!!! formula "The methods, for y′ = f(x, y)"

    | | |
    |---|---|
    | Explicit Euler | $y_{n+1} = y_n + h\,f(x_n, y_n)$ |
    | Implicit Euler | $y_{n+1} = y_n + h\,f(x_{n+1}, y_{n+1})$ |
    | Heun | $y_{n+1} = y_n + \tfrac{h}{2}(k_1 + k_2)$, with $k_1 = f(x_n, y_n)$ and $k_2 = f(x_n + h,\; y_n + h\,k_1)$ |
    | Midpoint | $y_{n+1} = y_n + h\,f\!\left(x_n + \tfrac{h}{2},\; y_n + \tfrac{h}{2}k_1\right)$ |
    | RK4 | $y_{n+1} = y_n + \tfrac{h}{6}(k_1 + 2k_2 + 2k_3 + k_4)$ |

    In RK4:

    $$\begin{aligned} k_1 &= f(x_n,\; y_n) & k_2 &= f\!\left(x_n + \tfrac{h}{2},\; y_n + \tfrac{h}{2}k_1\right) \\ k_3 &= f\!\left(x_n + \tfrac{h}{2},\; y_n + \tfrac{h}{2}k_2\right) & k_4 &= f(x_n + h,\; y_n + h\,k_3) \end{aligned}$$

| Type | Result |
|---|---|
| `ode("y'' + 4*y = 0", "y(0)=1, y'(0)=0")` | `y(x) = cos(2⋅x)` |
| `rk4(x + y, 0, 1, 0.1, 0.5)` | y' = x + y with y(0) = 1, step 0.1 up to x = 0.5: table with k₁…k₄ and error |
| `rk4_sys("y' = z, z' = -4*y", 0, [1, 0], 0.1, 1)` | system of ODEs: table with the k of each unknown at each step |
| `rk4_sys("y'' + 4*y = 0", 0, [1, 0], 0.1, 1)` | turns it into a system (y1 = y, y2 = y') and solves it the same way |

The ODE methods all have the same form, `method(f, x0, y0, h, xf)`: `euler` (or `euler_exp`), `euler_imp`, `heun`, `rk2` (or `midpoint`) and `rk4`. For systems, `method("equations", x0, [y0, …], h, xf)`: `euler_sys`, `euler_imp_sys` and `rk4_sys`. The equations go in quotes, separated by commas; the exact solution is only looked for if the system is linear with constant coefficients.

## Laplace

!!! formula "In formulas"

    $$F(s) = \mathcal{L}\{f(t)\} = \int_0^\infty f(t)\,e^{-st}\,\mathrm{d}t$$

    $$\mathcal{L}\{e^{at}f(t)\} = F(s - a) \qquad \mathcal{L}\{f(t - a)\,u(t - a)\} = e^{-as}F(s)$$

| Type | Result |
|---|---|
| `F = laplace(exp(-2*t)*sin(3*t))` | `F(s) = 3/(s² + 4·s + 13)`, with the property applied to each term and where it converges |
| `f = inverse_laplace((s + 3)/((s + 1)*(s + 2)^2))` | `f(t) = -t·exp(-2·t) + 2·exp(-t) - 2·exp(-2·t)`, with its partial fractions |
| `laplace("(t - 1)*u(t - 1) + 3*delta(t)")` | in quotes, the step `u` and the impulse `delta` also work |
| `laplace("exp(-a*t)*cos(w*t)")` | in quotes, parameters with a letter also work; they are assumed to be positive |
| `inverse_laplace("exp(-2*s)/(s^2 + 1)")` | with a delay: `sin(t - 2)·u(t - 2)` |

- `F.F` and `f.f` are the function, to keep working with it: `inverse_laplace(F.F/s)`, `plot(f.f, (t, 0, 5))`.
- The function is of `t`, and its transform, of `s`. They take no units.
- The inverse takes quotients of polynomials, also with delays. Before showing it, Sextant checks that its transform gives F(s) back.
- If the denominator has no exact roots, they are found with decimals.
- The steps are also exported to LaTeX.
