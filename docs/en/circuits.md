# Circuits

*Available from v1.2.0.*

An editor to draw circuits with the keyboard or the mouse and take them to LaTeX: the [circuitikz](https://ctan.org/pkg/circuitikz) code comes out ready to paste. Open it with `Ctrl+P` → *Circuits* or from the terminal:

```console
sextant circuits              # the editor, empty
sextant filter.sxc            # opens that circuit; if missing, it is created when saving
```

<img src="screenshots/circuits.svg" alt="Circuit editor: a DC voltage source, two resistors and another one turned 30 degrees, joined by wires, with their names, values and polarities" width="100%">

For now there are wires, resistors, and voltage and current sources, DC and AC.

## Drawing

1. Press the key of the element: `c` wire, `r` resistor, `v` or `V` DC or AC voltage source, `i` or `I` DC or AC current source.
2. `Enter` puts the first end at the cursor. Move it with the arrows and press `Enter` again.
3. `Esc` drops the tool.

With the mouse, drag from one end to the other. The line at the bottom always says which tool is active and what `Enter` does.

The grid points are 0.5 cm apart. Wires make their own elbow and go around whatever is in the way; `l` switches to straight wires in any direction. The other elements are at least 1.2 cm long, which is what their symbol takes on paper.

Two wires connect if they end at the same point or if one ends on the other. Where three or more meet, a node (●) appears. Two wires that only cross do not connect.

## Changing the drawing

Pick an element with `Tab`, with a click or by moving the cursor over it.

| Key | What it does |
|---|---|
| `Enter` or double click | edits the name, the value (with its unit: `10 [Ω]`, `230∠30° [V]`), the names of its voltage and current, and what is shown: name, value or both |
| `m`, or dragging by the middle | move; wires stretch and nothing disconnects |
| `e`, or dragging by an end | stretch; that end lets go of whatever it had |
| `g` | rotate 90° around the end nearest the cursor |
| `a` | turn to an exact angle, keeping the length. The cursor and the mouse then snap to that end, even if it is off the grid |
| `x` | swap the ends: reverses the polarity of a source |
| `o` | move the name and the value to the other side, keeping the polarity |
| `d` | duplicate: the copy follows the cursor until `Enter` and gets free names (R_1 → R_2) |
| `Backspace` | delete |
| `Ctrl+Z` · `Ctrl+Y` | undo · redo |
| `+` `-` or the wheel · `f` | zoom · fit the whole circuit on the screen |

### Several at once

`Space` adds the picked element to the group, or removes it; `Ctrl+A` picks them all, and dragging from an empty spot picks those entirely inside the box. `m`, `g`, `d`, `o` and `Backspace` act on the whole group and count as a single undo step. A group rotates around its center, so four turns bring it back to its place. `Esc` drops it.

## Signs

In a resistor, the current goes from the first end to the second and enters through the +. In a source it leaves through the +, which is at the second end. `x` reverses it.

## Taking it to LaTeX

- `Ctrl+L` copies the code. It works in terminals that support OSC 52 and, on macOS, in any of them.
- `Ctrl+E` saves it to a `.tex`, as a fragment for `\input` or as a complete document.
- `p` compiles it and opens the PDF in your viewer. LaTeX (`pdflatex`) must be installed. It is compiled in a temporary folder and is not allowed to run other programs.

The code carries all its style inside, so it looks the same in any document. The preamble needs `\usepackage{amsmath, siunitx, circuitikz}`, with circuitikz 1.4.6 (2022) or later.

If the circuit has an error (two elements with the same name, one hiding another…), the message line says so. You can go on drawing and save it, but not get the code until it is fixed.

## Saving

`Ctrl+S` saves and `Ctrl+O` opens. Circuits go in `.sxc` files: JSON text, with one element per line. A damaged file, or one from a newer Sextant, is not opened, and Sextant does not overwrite it without asking; nor one that another program has changed while you had it open.

With unsaved changes (● in the title), Sextant asks before quitting or opening another. It also keeps a recovery copy, like [the one of the Sheet](interface.md#unsaved-changes), renewed with every change.
