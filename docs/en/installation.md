# Installation

You need **Python 3.11 or later** and [pipx](https://pipx.pypa.io), which installs each Python program in its own environment:

```console
pipx install git+https://github.com/Dacongan/sextant
```

| To… | Type |
|---|---|
| upgrade to the latest version | `pipx upgrade sextant` |
| uninstall | `pipx uninstall sextant` |
| see the version | `sextant --version` |

Nothing needs compiling: every dependency, CoolProp included, is installed prebuilt. The tests run on every change on Linux, macOS and Windows, with Python 3.11 and 3.14. On Windows, quoted paths are written as they are: `file='C:\Users\me\ts.pdf'`.

## If something clashes

- **The `sextant` package on PyPI** is a different program (a Wikimedia tool for Helm) and is also imported as `sextant`, so the two cannot live in the same Python environment. With pipx there is no problem, because each program has its own environment. If you install Sextant with `pip` in an environment of your own, do not install the other one there.
- **The `sx` command** has the same name as the `sx` of lrzsz (XMODEM file transfer), which comes with some Linux distributions. Depending on the order of your `PATH`, `sx` may open that one instead of Sextant. `sextant` always works.
