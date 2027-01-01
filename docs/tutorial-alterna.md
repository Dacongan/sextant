# Circuito en alterna

Un motor se comporta como una resistencia de 12 Ω en serie con una bobina de 40 mH, conectado a 230 V y 50 Hz. **¿Cuánto consume, y qué condensador en paralelo sube su cos φ a 0.95?** Los datos son inventados.

Aprenderás a trabajar con fasores y a pasar entre binómica y polar.

## La impedancia

$$Z = R + \mathrm{j}\,\omega L \qquad \omega = 2\pi f$$

```sx
U = rect(230 [V], 0)
f = 50 [Hz]
R = 12 [ohm]
L = 40 [mH]
w = 2*pi*f [rad/s]                  // 314.16 rad/s
Z = R + j*w*L                       // (12 + 12.566j  =  17.376 ∠ 46.32°) Ω
```

- `j` es la unidad imaginaria.
- `rect(módulo, ángulo)` crea un fasor a partir de su módulo y su ángulo, **en grados**.
- Cada complejo sale en binómica y en polar. `pol` da solo el módulo y el ángulo.

## La corriente y las potencias

Con valores eficaces:

$$I = \frac{U}{Z} \qquad S = U\,I^{*} = P + \mathrm{j}\,Q \qquad \cos\varphi = \frac{P}{|S|}$$

```sx
I = U/Z                             // (9.1417 - 9.5732j  =  13.237 ∠ -46.32°) A
pol(I)                              // (13.237 A, -46.321)
S = power(U, I)                     // (2.1026 + 2.2018j  =  3.0445 ∠ 46.32°) kVA
P = re(S) [kW]                      // 2.1026 kW
Q = im(S) [kVAr]                    // 2.2018 kVAr
fp = re(S)/abs(S)                   // 0.69062
```

La corriente va 46° por detrás de la tensión. `Q` sale positiva porque la carga es inductiva.

## El condensador

La potencia activa no cambia. El condensador aporta la reactiva que sobra:

$$Q_2 = P\tan(\arccos 0.95) \qquad C = \frac{Q - Q_2}{\omega\,U^2}$$

```sx
Q_2 = P*tan(acos(0.95)) [kVAr]      // 0.69109 kVAr
C = (Q - Q_2)/(w*abs(U)^2) [uF]     // 90.904 μF
```

## La comprobación

Con el condensador puesto, la red da la suma de las dos corrientes:

```sx
I_C = U*j*w*C                       // (6.5684j  =  6.5684 ∠ 90.00°) A
I_T = I + I_C                       // (9.1417 - 3.0047j  =  9.6228 ∠ -18.19°) A
S_T = power(U, I_T)                 // (2.1026 + 0.69109j  =  2.2133 ∠ 18.19°) kVA
re(S_T)/abs(S_T)                    // 0.95
```

El cos φ es el pedido, y la corriente de la red baja de 13.2 A a 9.6 A con el mismo motor.

## Ahora tú

¿Qué condensador haría falta para un cos φ de 1?

??? tip "Solución"

    El condensador tiene que dar toda la reactiva: $C = Q/(\omega U^2)$. Añade a la hoja:

    ```sx
    C_1 = Q/(w*abs(U)^2) [uF]           // 132.49 μF
    ```

**Para seguir**: [Electricidad y fasores](electricidad.md), con cargas trifásicas y `compensar`, y [Circuitos](circuitos.md), donde el circuito se dibuja y se resuelve con sus pasos.
