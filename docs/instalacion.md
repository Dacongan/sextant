# Instalación

Necesitas **Python 3.11 o posterior** y [pipx](https://pipx.pypa.io), que instala programas de Python cada uno en su propio entorno:

```console
pipx install git+https://github.com/Dacongan/sextant
```

| Para… | Escribe |
|---|---|
| actualizar a la última versión | `pipx upgrade sextant` |
| desinstalar | `pipx uninstall sextant` |
| ver la versión | `sextant --version` |

No hace falta compilar nada: todas las dependencias, también CoolProp, se instalan ya compiladas. Los tests se ejecutan en cada cambio en Linux, macOS y Windows, con Python 3.11 y 3.14. En Windows, las rutas entre comillas se escriben tal cual: `file='C:\Users\yo\ts.pdf'`.
