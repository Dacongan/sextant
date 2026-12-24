# Demo animada del README en inglés: un Rankine escrito en desorden → Ctrl+R → solución → T-s exportado.
#
# Se regenera desde la raíz del repo, con el entorno de desarrollo creado (.venv):
#
#     vhs docs/en/demo.tape
#
# VHS no es una dependencia de Sextant: se instala aparte (brew install vhs ttyd).
# La hoja se copia a /tmp/sextant-demo-en para que el PDF exportado no caiga en el repo.

Output docs/en/demo.gif

Set Shell "bash"
Set FontSize 15
Set Width 1500
Set Height 860
Set Padding 16
Set Framerate 20
Set TypingSpeed 60ms
Set Theme { "background": "#000000", "foreground": "#33ff66", "cursor": "#ffb000", "selection": "#1f3d1f", "black": "#000000", "red": "#ff5555", "green": "#33ff66", "yellow": "#ffb000", "blue": "#5f87ff", "magenta": "#ff79c6", "cyan": "#5fd7d7", "white": "#c0c0c0", "brightBlack": "#5f6f5f", "brightRed": "#ff6e6e", "brightGreen": "#69ff94", "brightYellow": "#ffd166", "brightBlue": "#82aaff", "brightMagenta": "#ff92df", "brightCyan": "#a4ffff", "brightWhite": "#ffffff" }

Hide
Type `export PATH="$PWD/.venv/bin:$PATH" DEMO=/tmp/sextant-demo-en` Enter
Type `rm -rf "$DEMO" && mkdir -p "$DEMO"` Enter
Type `cp examples/en/rankine.sx "$DEMO/" && cd "$DEMO" && clear` Enter
Type "sextant --lang en --theme sextant rankine.sx" Enter
Sleep 4s
Show

# La hoja abierta: las ecuaciones van en cualquier orden y esperan a Ctrl+R.
Sleep 3s
Ctrl+R
Sleep 4s

# Baja hasta la línea del diagrama y ábrelo en el visor.
Down 30
Up
Sleep 1s
Ctrl+G
Sleep 3s

# Exporta el T-s a PDF.
Type "e"
Sleep 1s
Backspace 11
Type "ts.pdf"
Sleep 500ms
Enter
Sleep 3s

Hide
Escape
Ctrl+Q
