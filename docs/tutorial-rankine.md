# Ciclo Rankine

Una central de vapor trabaja entre 60 bar y 0.08 bar. El vapor entra en la turbina a 450 °C, y la turbina tiene un rendimiento isentrópico del 87 %. **¿Qué rendimiento tiene el ciclo y cuánta agua hace falta para dar 20 MW?** Los datos son inventados.

Aprenderás a calcular estados con `estado`, a usar sus propiedades y a dibujar el ciclo.

## Los datos

```sx
P_alta = 60 [bar]
P_baja = 0.08 [bar]
T_max = 450 [C]
eta_t = 0.87
W_neto = 20 [MW]
```

## Los estados

Un estado necesita **dos propiedades**, las que sean: P y T, P y s, P y x… El título `x` vale 0 en el líquido saturado y 1 en el vapor saturado.

1. Salida del condensador: líquido saturado.
2. Salida de la bomba: a alta presión y con la misma entropía, $s_2 = s_1$.
3. Entrada de la turbina: a 60 bar y 450 °C.
4. Salida de la turbina: primero la ideal, $s_{4s} = s_3$, y después la real.

$$\eta_t = \frac{h_3 - h_4}{h_3 - h_{4s}} \quad\Longrightarrow\quad h_4 = h_3 - \eta_t\,(h_3 - h_{4s})$$

```sx
e1 = estado('Water', P=P_baja, x=0)
e2 = estado('Water', P=P_alta, s=e1.s)
e3 = estado('Water', P=P_alta, T=T_max)
e4s = estado('Water', P=P_baja, s=e3.s)
h4 = e3.h - eta_t*(e3.h - e4s.h)            // 2258.6 kJ/kg
e4 = estado('Water', P=P_baja, h=h4)
e4.x                                        // 0.86778
```

Con el cursor en la línea de un estado, abajo sale su tabla completa. De cada uno puedes sacar lo que quieras: `e3.h`, `e3.s`, `e3.v`, `e3.T`…

La turbina acaba con un título de 0.87: un 13 % del agua sale ya líquida.

## Los balances

Por cada kilo de agua:

$$w_t = h_3 - h_4 \qquad w_b = h_2 - h_1 \qquad q_{in} = h_3 - h_2 \qquad \eta = \frac{w_t - w_b}{q_{in}}$$

```sx
w_t = e3.h - e4.h                           // 1044.4 kJ/kg
w_b = e2.h - e1.h                           // 6.0351 kJ/kg
q_in = e3.h - e2.h                          // 3123 kJ/kg
eta = (w_t - w_b)/q_in [%]                  // 33.247 %
m = W_neto/(w_t - w_b) [kg/s]               // 19.262 kg/s
```

La bomba gasta muy poco frente a lo que da la turbina, porque mueve líquido.

## El diagrama

```sx
diagrama(e1, e2, e3, e4)                    // ▸ gráfica 2D
```

Con el cursor en esa línea, `Ctrl+G` lo abre en grande. Desde ahí se exporta a PDF, SVG o PNG.

<img src="capturas/tutorial-rankine.svg" alt="Diagrama T-s del ciclo en el visor de Sextant, con la campana del agua y los cuatro estados" width="100%">

## Ahora tú

¿A qué presión tendría que estar el condensador para que el rendimiento bajase al 30 %?

??? tip "Solución"

    Da el rendimiento como dato y deja `P_baja` como incógnita, con un valor inicial (`~`) y sus límites. Después, `Ctrl+R`:

    ```sx-solve
    P_alta = 60 [bar]
    T_max = 450 [C]
    eta_t = 0.87
    eta = 30 [%]
    P_baja ~ 0.3 [bar]
    0.05 [bar] <= P_baja <= 5 [bar]
    e1 = estado('Water', P=P_baja, x=0)
    e2 = estado('Water', P=P_alta, s=e1.s)
    e3 = estado('Water', P=P_alta, T=T_max)
    e4s = estado('Water', P=P_baja, s=e3.s)
    h4 = e3.h - eta_t*(e3.h - e4s.h)
    eta = ((e3.h - h4) - (e2.h - e1.h))/(e3.h - e2.h)
    P_baja [bar]                                // 0.27712 bar
    ```

**Para seguir**: [Termodinámica](termodinamica.md), [sistemas de ecuaciones](hoja.md#sistemas-de-ecuaciones-ctrlr) y [tablas paramétricas](hoja.md#tablas-paramétricas-barrido), para ver cómo cambia η con la presión.
