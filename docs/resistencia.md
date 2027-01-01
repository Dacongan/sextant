# Resistencia de materiales

## Secciones

!!! formula "Centroide, Steiner y ejes principales"

    $$y_c = \frac{\sum A_i\,y_i}{\sum A_i} \qquad I_z = \sum\left(I_{z,i} + A_i\,d_{y,i}^2\right) \qquad W = \frac{I_z}{y_{\text{máx}}} \qquad i_z = \sqrt{\frac{I_z}{A}}$$

    $$I_{1,2} = \frac{I_z + I_y}{2} \pm \sqrt{\left(\frac{I_z - I_y}{2}\right)^2 + I_{zy}^2}$$

`seccion` calcula la sección de una viga a partir de sus piezas. Da el área, el centroide, las inercias, los módulos resistentes y los radios de giro, la dibuja con sus ejes y enseña la tabla de Steiner.

```
s = seccion(rectangulo(12 [cm], 1 [cm]), rectangulo(0.5 [cm], 19 [cm]))

sección de 2 piezas · A = 21.5 cm² · I_z = 817.02 cm⁴
A    21.5 cm²                          y
y_c  4.9186 cm desde arriba            │
I_z  817.02 cm⁴                 ⠛⠛⠛⠛⠛⠛⢻⡟⠛⠛⠛⠛⠛⠛
I_y  144.2 cm⁴                        ⢸⡇
W₁   166.11 cm³ (arriba)      ────────⢸●──────── z
W₂   54.174 cm³ (abajo)               ⢸⡇
…
pieza                          A [cm²]  y [cm]  I propio [cm⁴]  d_y [cm]  A·d_y² [cm⁴]
1      rectángulo 12 × 1 cm         12     0.5               1   -4.4186        234.29
2      rectángulo 0.5 × 19 cm      9.5    10.5          285.79    5.5814        295.94
Σ                                 21.5                  286.79                  530.23
y_c = ΣA·y / ΣA = 105.75 / 21.5 = 4.9186 cm
I_z = Σ(I propio + A·d_y²) = 286.79 + 530.23 = 817.02 cm⁴
```

| Escribe | Pieza |
|---|---|
| `rectangulo(12 [cm], 1 [cm])` | base y altura |
| `circulo(10 [cm])` · `tubo(10 [cm], 5 [mm])` | diámetro · diámetro exterior y espesor |
| `triangulo(6 [cm], 9 [cm])` | isósceles, con la base abajo |
| `poligono([0 0; 5 0; 0 8] [cm])` | sus esquinas en orden, una por fila: x hacia la derecha e y hacia abajo |
| `perfil_I(300 [mm], 150 [mm], 7.1 [mm], 10.7 [mm], 15 [mm])` | doble T: canto h, ancho b, alma tw, alas tf y radio de acuerdo r (sin él, 0) |
| `perfil_U(180 [mm], 70 [mm], 8 [mm], 11 [mm], 11 [mm])` | U puesta como la letra, con las alas hacia arriba: h es el largo del alma y b, el de las alas |
| `perfil('IPE 300')` | un perfil de [tu CSV](#tus-perfiles) |

**Dónde va cada pieza.** Van centradas y de arriba abajo: cada una sube hasta tocar lo que tiene encima. Así, un UPN con las alas hacia abajo se apoya por el alma en el IPN, y no por la punta de las alas:

```
c = seccion(perfil_U(180 [mm], 70 [mm], 8 [mm], 11 [mm], 11 [mm], giro=180), perfil_I(300 [mm], 125 [mm], 10.8 [mm], 16.2 [mm]))
```

- `x=` e `y=` ponen el **centroide** de la pieza donde quieras: x desde el eje central, positiva hacia la derecha, e y desde arriba.
- `giro=` la gira en grados, en sentido antihorario.
- `hueco=True` quita material. Un hueco necesita su `y`: `rectangulo(16 [cm], 26 [cm], y=15 [cm], hueco=True)`.
- Si dos piezas se pisan o un hueco se sale del material, da un error y dice a qué altura.

**Qué da.** `s.A`, `s.yc`, `s.xc`, `s.h`, `s.Iz`, `s.Iy`, `s.Izy`, `s.W1`, `s.W2`, `s.iz`, `s.iy`, `s.I1`, `s.I2` y `s.theta`.

- **y_c se mide desde arriba.** I_z es la inercia respecto al eje horizontal que pasa por el centroide, e I_y, respecto al vertical.
- W₁ = I_z/y_c es el de la fibra de arriba, y W₂, el de la de abajo.
- El signo de I_zy es con z hacia la derecha e y hacia arriba. θ va del eje z al eje de I₁, la inercia mayor, en sentido antihorario. Si I_zy no es 0, avisa: σ = M·y/I_z no vale tal cual.
- Los números salen en la unidad de la primera pieza, con una potencia de 10 si son muy grandes: `140.15·10⁶ mm⁴`.

### El momento estático Q

!!! formula "Cortante"

    $$Q(y) = A'\,\bar y' \qquad \tau = \frac{V\,Q}{I_z\,b}$$

    $A'$ es el área que queda por encima de la fibra e $\bar y'$, la distancia de su centroide al eje neutro.

`s.Q(y)` da el momento estático de la parte que queda **por encima** de esa altura, medida desde arriba, y el ancho b en esa fibra. Sin altura, en el eje neutro, donde es máximo.

```
V = 10 [kN]
q = s.Q()                          Q = 56.862 cm³ · b = 0.5 cm
tau = V*q.Q/(s.Iz*q.b) [MPa]       13.919 MPa
ala = s.Q(1 [cm])                  Q = 53.023 cm³ · b = 12 cm justo encima y 0.5 cm justo debajo
V*ala.Q/(s.Iz*ala.b) [MPa]         [0.54082 MPa, 12.98 MPa]
```

Donde el ancho cambia de golpe, `b` lleva los dos, el de encima y el de debajo, y la tensión sale también dos veces. Por separado son `ala.b1` y `ala.b2`. `q.A` es el área de la parte de encima y `q.y`, la distancia de su centroide al eje neutro.

### Tus perfiles

Sextant no trae tablas de perfiles: calcula cada uno con sus medidas y sus radios de acuerdo. Si usas siempre los mismos, apúntalos en un CSV tuyo, `perfiles.csv`, en la carpeta `.config/sextant` de tu usuario. Se queda en tu ordenador. Las medidas van en mm y el tipo es `I` (también para los HE) o `U`:

```
nombre,tipo,h,b,tw,tf,r
IPE 300,I,300,150,7.1,10.7,15
```

- `perfil('IPE 300')` o `perfil('ipe300')`, da igual. Valen `;` como separador y la coma decimal.
- Otro archivo: `perfil('IPE 300', file='mis_perfiles.csv')`. Una hoja con `perfil` necesita ese CSV: si la compartes, pasa también el archivo o escribe las medidas.

**Ojo con los IPN y los UPN: sus alas son inclinadas.** `perfil_I` y `perfil_U` tienen las alas de espesor constante, como los IPE y los HE. Las de los IPN y los UPN se afinan hacia la punta, y con sus medidas nominales el resultado sale **por encima del real**. En el IPN 300 y en los UPN 180, 200 y 300, frente al prontuario de Ensidesa: el área, un 2 %; I_z, un 3 %; e **I_y, entre un 15 y un 18 %**. Para comprobar una pieza en el eje débil, o su pandeo, usa el I_y de la tabla del fabricante. Sextant lo avisa con ⚠ en la línea: siempre en los perfiles que se llaman IPN o UPN, y también cuando no puede saberlo, es decir, en `perfil_I` y `perfil_U` con radio de acuerdo y en los perfiles de tu CSV con otro nombre. En los IPE, HE, HL, HD, HP y UPE, y en los que no llevan radio, no hay aviso.

En LaTeX (`Ctrl+L`), una sección sale dibujada a escala con TikZ, con sus cotas, la tabla de Steiner y las cuentas. El preámbulo necesita entonces también `tikz`. La hoja [`viga_armada.sx`](https://github.com/Dacongan/sextant/blob/main/examples/viga_armada.sx) comprueba una viga de tres chapas.

## Vigas

!!! formula "En fórmulas"

    $$\frac{\mathrm{d}V}{\mathrm{d}x} = -q \qquad \frac{\mathrm{d}M}{\mathrm{d}x} = V \qquad E\,I_z\,v'' = M$$

    $$\sigma = \frac{N}{A} - \frac{M\,y}{I_z} \qquad \tau = \frac{V\,Q}{I_z\,b} \qquad f = \frac{V\,Q}{I_z}$$

    Con $q$ hacia abajo, e $y$ y $v$ hacia arriba desde el centroide.

`viga` resuelve una viga recta con sus vínculos y sus cargas, también si es hiperestática. Da las reacciones y las leyes de N, V y M por tramos. Con la [sección](#secciones) da además σ, τ y el flujo rasante, y con E, los giros y la flecha.

```
v = viga(8 [m], empotrado(0 [m]), apoyo(8 [m]), repartida(5 [kN/m]), carga(20 [kN], 4 [m]))

viga de 8 m, hiperestática de grado 1 · M máx = −70 kN·m en A
R_A      38.75 kN  hacia arriba
M_A      −70 kN·m  tracciona arriba; el empotramiento hace un momento antihorario
R_B      21.25 kN  hacia arriba
M máx +  45 kN·m   en x = 4 m, tracciona abajo
M máx −  −70 kN·m  en A, tracciona arriba
V máx    38.75 kN  en A
…
3. Compatibilidad: con los vínculos puestos, esos puntos no se mueven
   flecha en B: 3626.7 − 170.67·R_B = 0  → R_B = 21.25 kN
```

Primero va la longitud y, detrás, los vínculos y las cargas en cualquier orden. x se mide desde el extremo izquierdo.

| Escribe | Qué es |
|---|---|
| `apoyo(8 [m])` | apoyo. El primero es fijo y los demás, deslizantes; si hay un empotramiento, todos deslizantes. `fijo=True` lo cambia |
| `empotrado(0 [m])` | empotramiento, en un extremo |
| `rotula(4 [m])` | rótula intermedia: ahí M vale 0 |
| `carga(20 [kN], 4 [m])` | fuerza hacia abajo. Con `angulo=30`, inclinada 30° desde la vertical: empuja hacia abajo y hacia la derecha |
| `repartida(5 [kN/m])` · `repartida(5 [kN/m], 2 [m], 6 [m])` | carga repartida hacia abajo, en toda la viga o de un punto a otro |
| `repartida(0 [kN/m], 0 [m], 6 [m], 12 [kN/m])` | triangular o trapecial: del primer valor al último |
| `momento(12 [kN*m], 3 [m])` | momento aplicado, en sentido horario |

Los apoyos se llaman A, B, C… de izquierda a derecha. Una carga negativa va en el sentido contrario.

**Qué da.** `v.RA`, `v.HA` y `v.MA` (y las de los demás apoyos); `v.Mmax` y `v.xMmax`, y lo mismo con V y N; `v.M(3 [m])`, `v.V(3 [m])` y `v.N(3 [m])` en cualquier punto. Donde la ley salta, salen los dos valores, el de la izquierda y el de la derecha.

- Con `seccion=s`: `v.sigma` y `v.tau`, los valores máximos; `v.sigma_t` y `v.sigma_c`, la mayor tracción y la mayor compresión, y `v.f`, el flujo rasante en la unión entre piezas. También `v.sigma_vm`, la mayor tensión de Von Mises, que en la tabla sale como «σ_VM máx» con su punto, y [`v.mohr(x, y)`](#en-una-viga), el estado de un punto.
- Con `E=210 [GPa]`: `v.flecha` y `v.xflecha`, `v.v(3 [m])` y `v.giro(0 [m])`, en radianes.
- Con `sigma_e=275 [MPa]`: `v.eta`, la seguridad frente al límite elástico, y `v.W`, el módulo resistente que hace falta. Con `gamma_M=1.05` dice también si cumple.

**Los signos**

- V es positivo si la fuerza sube en la cara izquierda del corte. M es positivo si tracciona la fibra de abajo, y N, si es de tracción.
- `v.MA` es el flector en el empotramiento, con su signo.
- v es positiva hacia arriba y el giro, en sentido antihorario: EI·v″ = M. La flecha de una viga cargada sale así negativa. En la tabla va siempre con palabras: «1.9774 mm hacia abajo».

**Los pasos.** Primero el equilibrio, luego las leyes y después las tensiones, los giros y la flecha. Si la viga es hiperestática, se quitan los vínculos que sobran, se calcula lo que se mueve cada punto con cada carga (superposición) y se plantea la compatibilidad. El grado cuenta también los vínculos horizontales, como en clase: una biempotrada es de grado 3, uno en horizontal.

<img src="capturas/viga.svg" alt="Diagramas de V, M y la deformada de la viga de vigas.sx en el visor" width="100%">

**Los diagramas.** `plot(v)` dibuja V, M y, si los hay, N y la deformada, uno debajo de otro y con los valores en los puntos importantes. **El flector positivo se dibuja hacia abajo**, en el lado de la fibra traccionada. `plot(v, file='viga.pdf')` los exporta.

**Con incógnitas.** Una carga, una distancia o una medida de la sección pueden ser desconocidas, y `Ctrl+R` las halla:

```
s = seccion(rectangulo(b, 2*b))
v = viga(6 [m], apoyo(0 [m]), apoyo(6 [m]), carga(20 [kN], 3 [m]), seccion=s)
v.sigma = 10 [MPa]
b ~ 150 [mm]                       b = 165.1 mm
```

**En LaTeX** (`Ctrl+L`) salen la viga dibujada, los valores y los pasos. Si tienes el paquete de macros `resistencia_macros.sty`, junto al `.tex` o instalado, la viga sale con sus símbolos, y debajo los diagramas con `\ley`. LaTeX lo decide al compilar: sin él, sale la viga en TikZ.

**Lo que no calcula**: la flecha por cortante, el pandeo (para una barra comprimida, [`pandeo`](#pandeo)), la torsión, los apoyos elásticos ni los asientos. La sección y E son las mismas en toda la viga. Si falta un vínculo o la viga es un mecanismo, lo dice y no da números.

La hoja [`vigas.sx`](https://github.com/Dacongan/sextant/blob/main/examples/vigas.sx) resuelve una viga hiperestática y la misma con una rótula.

## Tensiones

!!! formula "En fórmulas"

    $$\sigma_{1,2} = \frac{\sigma_x + \sigma_y}{2} \pm \sqrt{\left(\frac{\sigma_x - \sigma_y}{2}\right)^2 + \tau_{xy}^2} \qquad \tan 2\theta = \frac{2\,\tau_{xy}}{\sigma_x - \sigma_y}$$

    $$\sigma_{VM} = \sqrt{\sigma_x^2 - \sigma_x\sigma_y + \sigma_y^2 + 3\,\tau_{xy}^2} \qquad \sigma_{\text{Tresca}} = 2\,\tau_{\text{máx}}$$

`mohr` estudia un punto con tensión plana. Da las tensiones principales y su dirección, la τ máxima, Von Mises y Tresca, con los pasos. Dibuja el círculo de Mohr y, al lado, el cuadradito como está y girado.

```
m = mohr(80 [MPa], -20 [MPa], 30 [MPa], sigma_e=275 [MPa], gamma_M=1.05)

σ₁                 88.31 MPa   a 15.48° del eje x
σ₂                 −28.31 MPa  a −74.52° del eje x
τ máx en el plano  58.31 MPa   a −29.52° y 60.48° del eje x
τ máx absoluta     58.31 MPa   la misma
σ_VM               105.36 MPa  Von Mises
σ_Tresca           116.62 MPa  Tresca: 2·τ máx absoluta
η_VM               2.6102      σ_e = 275 MPa y γ_M = 1.05: cumple
…
```

Los datos son σ_x, σ_y y τ_xy. Los que no se escriben valen 0: `mohr(125 [MPa])` es tracción simple.

**Qué da.** `m.sigma1`, `m.sigma2`, `m.theta`, `m.tau_plano`, `m.tau_max`, `m.sigma_vm` y `m.sigma_tresca`. Con `sigma_e`, también `m.eta_vm` y `m.eta_tresca`, y con `gamma_M` dice si cumple. `m.plano(25)` da σ y τ en el plano girado 25°.

**Los signos**

- σ es positiva a tracción. **τ_xy es positiva si sube en la cara derecha.**
- Los ángulos se miden desde el eje x, en sentido antihorario.
- En el círculo, τ va hacia arriba si tiende a girar la pieza en sentido horario. Así, girar φ en la pieza es girar 2φ en el círculo, **en el mismo sentido**. X es la cara derecha e Y, la de arriba.
- Por eso `m.plano(0).tau` sale con el signo contrario a τ_xy: una τ_xy que sube por la derecha gira la pieza en sentido antihorario.
- Para que no haya dudas, `m.plano(…)` da τ con los dos signos. Con τ_xy = +30 MPa, `m.plano(0)` dice «τ_φ = −30 MPa (en el convenio de τ_xy, +30)». El segundo número es la τ_xy que tendría la pieza si se girase φ el eje x: positiva si sube en la cara del plano, mirándola como la cara derecha. Son la misma tensión. `m.plano(0).tau` guarda la primera.

**Las dos τ máximas.** La tercera tensión principal, perpendicular al plano, vale 0 y también cuenta. Si σ₁ y σ₂ tienen el mismo signo, la τ máxima está fuera del plano: con 100 y 60 MPa es 50 MPa, y no 20, y Tresca da 100 MPa. `m.tau_plano` es la del plano y `m.tau_max`, la absoluta.

**El dibujo.** `plot(m)` lo abre a pantalla completa y `plot(m, file='mohr.pdf')` lo exporta. En LaTeX (`Ctrl+L`) sale en TikZ, con los valores y los pasos.

<img src="capturas/mohr.svg" alt="Círculo de Mohr de tensiones.sx en el visor, con el cuadradito como está y girado" width="100%">

### En una viga

`v.mohr(3 [m], 5 [cm])` da el estado de un punto de una [viga](#vigas) con sección, con x desde la izquierda e y **desde arriba**. `v.mohr()` busca el punto con mayor Von Mises, que no siempre está en la fibra de arriba o en la de abajo: en una doble T corta suele estar donde el alma toca el ala.

```
q = v.mohr()                       en A, a 15 mm de arriba (justo debajo)
v.mohr(0 [m], 15 [mm]).debajo      en el alma, justo debajo del ala
```

- Donde el ancho cambia de golpe salen los dos estados, `.encima` y `.debajo`. Donde saltan V, M o N, `.izquierda` y `.derecha`.
- V positivo baja por la cara derecha del trozo, al revés que τ_xy. Por eso τ_xy = −V·Q/(I·b), y σ_x = N/A − M·y/I, con y hacia arriba desde el centroide.

**Lo que no calcula**: tensiones en tres dimensiones ni concentraciones de tensiones. En una viga, tampoco la σ_y que hay debajo de una carga ni las τ horizontales de las alas.

## Pandeo

!!! formula "En fórmulas"

    $$L_k = \beta L \qquad \lambda = \frac{L_k}{i} \qquad \sigma_E = \frac{\pi^2 E}{\lambda^2} \qquad \lambda_{\text{lím}} = \pi\sqrt{\frac{E}{\sigma_e}}$$

    $$\sigma_c = \begin{cases} \sigma_E & \text{si } \sigma_E \le \sigma_e/2 \quad\text{(Euler)} \\[4pt] \sigma_e\left(1 - \dfrac{\sigma_e}{4\,\sigma_E}\right) & \text{si no (Johnson-Ostenfeld)} \end{cases}$$

    Con el Eurocódigo 3, con $\bar\lambda = \lambda/\lambda_{\text{lím}}$ y la imperfección $\alpha$ de la curva elegida. Si $\bar\lambda \le 0.2$, $\chi = 1$:

    $$\Phi = \tfrac{1}{2}\left[1 + \alpha\,(\bar\lambda - 0.2) + \bar\lambda^2\right] \qquad \chi = \frac{1}{\Phi + \sqrt{\Phi^2 - \bar\lambda^2}} \le 1 \qquad N_{b,Rd} = \frac{\chi\,A\,\sigma_e}{\gamma_{M1}}$$

`pandeo` da la carga con la que pandea una barra comprimida, en los dos planos. Sus datos son la sección, la longitud, E y el límite elástico.

```
t = seccion(tubo(88.9 [mm], 5 [mm]))
p = pandeo(t, 4 [m], 210 [GPa], 275 [MPa], apoyos='empotrada-libre', N=20 [kN])

plano    β  L_k [m]  i [mm]  λ       σ_E [MPa]  P_cr [kN]
los dos  2  8        29.716  269.22  28.596     37.687

λ         269.22      los dos planos, igual
λ_lím     86.815      donde σ_E = σ_e
P_c       37.687 kN   la carga con la que pandea
n         1.8844      P_c/N, con N = 20 kN
…
```

| `apoyos=` | β |
|---|---|
| `'empotrada-libre'` | 2 |
| `'biarticulada'` o `'articulada-articulada'` (si no se dice nada) | 1 |
| `'empotrada-articulada'` | 0.7 |
| `'biempotrada'` o `'empotrada-empotrada'` | 0.5 |

También vale el número: `beta=0.7`.

**Un dato distinto en cada plano** va por parejas: primero el del plano xy, en el que la barra se flexiona alrededor del eje z (I_z), y luego el del plano xz (I_y). Por ejemplo, `pandeo(s, (6 [m], 3 [m]), …)`, `beta=(1, 0.5)` o `curva=('b', 'c')`. Manda el plano con más esbeltez.

**Qué fórmula se usa**

- Si σ_E ≤ σ_e/2, vale **Euler**: σ_c = σ_E = π²E/λ².
- Si no, **Johnson-Ostenfeld**: σ_c = σ_e·(1 − σ_e/(4σ_E)). Nunca pasa de σ_e, por corta que sea la barra.
- λ_lím = π·√(E/σ_e) es la esbeltez con la que σ_E = σ_e. Hay problemas que dan Euler por bueno desde ahí. Entre λ_lím y √2·λ_lím los dos criterios no coinciden: se enseñan los dos resultados, y `p.Pc` es el de Johnson-Ostenfeld.

**Eurocódigo 3.** Con `curva='a'` calcula χ y N_b,Rd según EN 1993-1-1:2005, apartado 6.3.1. La curva (a0, a, b, c o d) la eliges tú, con la tabla 6.2 de la norma. γ_M1 vale 1.05 si no pones otro con `gamma_M1=`: mira el de tu anejo nacional.

**Secciones sin simetría.** Si los ejes z e y no son los principales, la barra pandea alrededor del de menor inercia: se usan I₁ e I₂. Si además los datos cambian de un plano a otro, se toma lo más desfavorable, y avisa.

**Qué da.** `p.Pcr`, `p.Pc`, `p.sigma_c`, `p.esbeltez`, `p.lambda_lim`, `p.n`, `p.chi` y `p.Nb`, y los de cada plano en `p.xy` y `p.xz`. `plot(p)` dibuja σ frente a λ, con la barra marcada.

**Lo que no calcula**: el pandeo por torsión, el pandeo lateral de vigas, la abolladura de chapas ni la flexión con compresión. Los perfiles abiertos de pared delgada pueden pandear antes por torsión.

La hoja [`tensiones.sx`](https://github.com/Dacongan/sextant/blob/main/examples/tensiones.sx) tiene un punto con su círculo, una viga corta y un puntal.
