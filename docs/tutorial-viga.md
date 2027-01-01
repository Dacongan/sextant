# Una viga

Una viga de 5 m, apoyada en los extremos, lleva 9 kN/m en toda su longitud y 15 kN a 2 m del apoyo izquierdo. Es una doble T de acero de 240 × 120 mm, con 6 mm de alma y 10 mm de alas. **¿Aguanta, y cuánto baja?** Los datos son inventados.

Aprenderás a definir una sección y una viga, y a leer sus resultados.

## La sección

```sx
s = seccion(perfil_I(240 [mm], 120 [mm], 6 [mm], 10 [mm]))
s.Iz [cm^4]                         // 3708.4 cm⁴
s.W1 [cm^3]                         // 309.03 cm³
```

Con el cursor en la primera línea ves la sección dibujada y sus propiedades. Las medidas son el canto, el ancho, el alma y el ala.

## La viga

Primero va la longitud y, detrás, los apoyos y las cargas en cualquier orden. `x` se mide desde la izquierda.

```sx
v = viga(5 [m], apoyo(0 [m]), apoyo(5 [m]), repartida(9 [kN/m]), carga(15 [kN], 2 [m]), seccion=s, E=210 [GPa], sigma_e=275 [MPa], gamma_M=1.05)
v.RA                                // 31.5 kN
v.RB                                // 28.5 kN
v.Mmax                              // 45 kN·m
v.xMmax                             // 2 m
```

Compruébalo a mano, tomando momentos en el apoyo derecho:

$$R_A = \frac{9\cdot 5}{2} + \frac{15\cdot 3}{5} = 31.5\ \text{kN} \qquad M(2) = 31.5\cdot 2 - \frac{9\cdot 2^2}{2} = 45\ \text{kN·m}$$

El máximo está bajo la carga, porque ahí el cortante cambia de signo.

## Los diagramas

```sx
plot(v)                             // ▸ gráfica 2D
```

`Ctrl+G` los abre en grande. El flector positivo se dibuja hacia abajo, en el lado de la fibra traccionada.

<img src="capturas/tutorial-viga.svg" alt="Diagramas de cortante, flector y deformada de la viga en el visor" width="100%">

## ¿Aguanta?

$$\sigma_{\text{máx}} = \frac{M_{\text{máx}}}{W} \qquad \eta = \frac{\sigma_e}{\sigma_{VM}}$$

```sx
v.sigma                             // 145.62 MPa
v.Mmax/s.W1 [MPa]                   // 145.62 MPa
v.eta                               // 1.8885
v.flecha [mm]                       // -14.148 mm
5000 [mm]/abs(v.flecha)             // 353.42
```

- La tensión máxima coincide con la cuenta a mano.
- La seguridad frente al límite elástico es 1.89, mayor que el $\gamma_M$ de 1.05: **aguanta**.
- La flecha es negativa porque va hacia abajo. Es una parte entre 353 de la longitud.

Los pasos completos, con el equilibrio y las leyes por tramos, salen debajo con el cursor en la línea de `v`.

## Ahora tú

¿Qué ancho de alas hace falta para que la tensión no pase de 100 MPa?

??? tip "Solución"

    Deja el ancho `b` como incógnita, fija la tensión y pulsa `Ctrl+R`:

    ```sx-solve
    s = seccion(perfil_I(240 [mm], b, 6 [mm], 10 [mm]))
    v = viga(5 [m], apoyo(0 [m]), apoyo(5 [m]), repartida(9 [kN/m]), carga(15 [kN], 2 [m]), seccion=s)
    v.sigma = 100 [MPa]
    b ~ 120 [mm]
    b [mm]                              // 183.91 mm
    ```

**Para seguir**: [Resistencia de materiales](resistencia.md), con vigas hiperestáticas, círculo de Mohr y pandeo, y [Estructuras](estructuras.md), para dibujarla en LaTeX.
