# Instalación

Necesitas **Python 3.11 o posterior** y [pipx](https://pipx.pypa.io), que instala programas de Python cada uno en su propio entorno:

```console
pipx install sextant-eng
```

El paquete se llama `sextant-eng`, pero el comando es `sextant`.

| Para… | Escribe |
|---|---|
| actualizar a la última versión | `pipx upgrade sextant-eng` |
| desinstalar | `pipx uninstall sextant-eng` |
| ver la versión | `sextant --version` |

No hace falta compilar nada: todas las dependencias, también CoolProp, se instalan ya compiladas. Los tests se ejecutan en cada cambio en Linux, macOS y Windows, con Python 3.11 y 3.14. En Windows, las rutas entre comillas se escriben tal cual: `file='C:\Users\yo\ts.pdf'`.

## Si algo choca

- **Si instalaste Sextant desde GitHub antes de la v0.9.1**, el paquete se llamaba `sextant`. Quita aquella instalación con `pipx uninstall sextant` antes de instalar `sextant-eng`. Tus hojas `.sx` no se tocan.
- **El paquete `sextant` de PyPI** es otro programa (una herramienta de Wikimedia para Helm) y también se importa como `sextant`, así que no pueden estar los dos en el mismo entorno de Python. Con pipx no hay problema, porque cada programa va en su entorno. Si instalas Sextant con `pip` en un entorno propio, no instales también aquel.
- **El comando `sx`** se llama igual que el `sx` de lrzsz (envío de archivos por XMODEM), que viene instalado en algunas distribuciones de Linux. Según el orden de tu `PATH`, `sx` puede abrir aquel en lugar de Sextant. `sextant` funciona siempre.
