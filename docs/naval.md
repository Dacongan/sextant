# Ingeniería naval

Hidrostática con datos tabulados, como en Teoría del Buque: flotación, volumen de carena por cuadernas o por flotaciones, e hidrostáticas completas desde la cartilla de semimangas. Cada resultado trae la tabla de multiplicadores, productos y sumas de la regla elegida (Simpson 1/3, Simpson 3/8 o trapecios). La cartilla se pega como una matriz: `[0 0.9 1.2; 0 2.4 3.0; …]`.

!!! formula "En fórmulas"

    Con las semimangas $y$, las áreas de flotación $A_F$ y las de las cuadernas $A_C$:

    $$A_F = 2\int y\,\mathrm{d}x \qquad X_F = \frac{2}{A_F}\int x\,y\,\mathrm{d}x \qquad I_T = \frac{2}{3}\int y^3\,\mathrm{d}x$$

    $$\nabla = \int A_C\,\mathrm{d}x = \int A_F\,\mathrm{d}z \qquad KB = \frac{1}{\nabla}\int z\,A_F\,\mathrm{d}z \qquad BM = \frac{I}{\nabla}$$

    $$KM = KB + BM \qquad GM = KM - KG \qquad GZ = GM\,\sin\varphi \quad\text{(escoras pequeñas)}$$

```
"Cartilla: filas = cuadernas (de popa a proa), columnas = flotaciones (desde la quilla)"
Y = [0 0.9 1.2; 0 2.4 3.0; 0 3.0 3.6; 0 2.6 3.2; 0 1.0 1.4]
r = hidrostaticas(Y, hx=10 [m], hz=1 [m])      ∇ = 324.89 m³, Δ = 333.01 t, KB = 1.2367 m, KM_T = 3.5407 m  (Simpson 1/3)
r.kb                                           1.2367 m
```

| Escribe | Resultado |
|---|---|
| `flotacion([0 3 4 3 0], 10 [m])` | área de flotación A_F, centro de flotación XF e inercias I_T e I_L, con la tabla de Simpson |
| `carena_cuadernas([0 8 12 9 0], 10 [m])` | volumen de carena ∇ y LCB con las áreas de las cuadernas (curva de áreas) |
| `carena_flotaciones([0 186 231], 1 [m])` | volumen de carena ∇, KB y calado con las áreas de las flotaciones |
| `hidrostaticas(Y, hx=10 [m], hz=1 [m])` | todo lo anterior desde la cartilla, más Δ, BM, KM y TPC (`rho=1.025` en t/m³) |
| `estabilidad(r, kg=4.6 [m], heel=5)` | estabilidad inicial con las hidrostáticas `r`: GM, brazo GZ y momento adrizante para esa escora en grados (+ a estribor) |
| `curva_gz(Y, hx=8 [m], hz=1.5 [m], T=6 [m], kg=6.2 [m])` | curva GZ de 0° a 90°: GZ máximo, ángulo de anulación, áreas bajo la curva y criterios de la OMI |
| `diagrama_gz(G, file='gz.pdf')` | gráfica de la curva `G`, exportable a PDF, SVG o PNG |

- `rule='simpson'` (Simpson 1/3, por defecto), `rule='3/8'` o `rule='trapecios'`. Si el número de intervalos no vale para la regla, el error dice en qué cuaderna o flotación falla.
- `estabilidad` usa GZ = GM·sen φ, que solo vale para escoras pequeñas: por encima de 10° sale un aviso. Para escoras grandes está [`curva_gz`](#curva-gz-a-grandes-ángulos).
- `sextant naval` abre todo esto en una pantalla propia, con el [casco en 3D](interfaz.md#ingeniería-naval).
- x se mide desde la perpendicular de popa (la primera cuaderna está en `x0`, por defecto 0) y z desde la quilla (`z0`). La maestra es el centro de las cuadernas y las distancias a ella son positivas hacia proa.
- Semimangas y áreas van en m y m²; los pasos aceptan unidades (`10 [m]`, `200 [cm]`) o un número en metros.

## Curva GZ a grandes ángulos

!!! formula "En fórmulas"

    $$GZ(\varphi) = y_B\cos\varphi + (z_B - KG)\sin\varphi$$

    $(y_B, z_B)$ es el centro de carena de la flotación inclinada que mantiene el desplazamiento.

```
G = curva_gz(Y, hx=8 [m], hz=1.5 [m], T=6 [m], kg=6.2 [m])
G.gz_max                                       0.51871 m
G.vanish                                       56.987 deg
diagrama_gz(G)                                 ▸ gráfica 2D
```

La cartilla `Y` tiene que llegar **hasta la cubierta**, con filas para las cuadernas y columnas para las flotaciones desde la quilla. El calado `T` va aparte y puede ser cualquiera por debajo de la última flotación. La hoja [`estabilidad.sx`](https://github.com/Dacongan/sextant/blob/main/examples/estabilidad.sx) trae el ejemplo completo.

Para cada escora se busca la flotación inclinada que mantiene el desplazamiento, y GZ = y_B·cos φ + (z_B − KG)·sen φ. Los datos del resultado son `gm`, `gz_max`, `heel_max` (la escora del máximo), `vanish` (ángulo de anulación), `loll` (escora de equilibrio si GM < 0), `deck` (escora a la que se moja la cubierta), `area30`, `area40`, `area30_40` y `area_total` (hasta la anulación).

- **La última flotación de la cartilla se toma como cubierta**, estanca y sin arrufo. El resultado avisa de la escora a la que se moja: desde ahí, la curva solo vale si de verdad es la cubierta. No cuentan las superestructuras.
- El barco no cambia de trimado al escorar.
- Entre flotaciones, el costado sigue una curva suave que pasa por todos los puntos de la cartilla. Por eso el volumen y el GM pueden diferir un poco de los de `hidrostaticas`, que integra también en altura con la regla elegida.
- Los criterios son los generales del [Código IS 2008 de la OMI, resolución MSC.267(85), parte A, 2.2](<https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.267(85).pdf>). **Sextant no conoce el ángulo de inundación**: si es menor de 40°, las áreas de 0° a 40° y de 30° a 40° se cuentan solo hasta él, y un criterio que aquí cumple puede no cumplir. Tampoco entra el criterio meteorológico. El KG tiene que llevar ya la corrección por superficies libres. Es una comprobación orientativa: no sustituye al estudio de estabilidad del buque.
