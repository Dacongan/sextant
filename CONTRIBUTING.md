# Contributing

[Leer en español](https://github.com/Dacongan/sextant/blob/main/CONTRIBUTING.es.md)

## General idea

- The functions in `src/sextant/modules/` are **pure functions**: they receive data and return results. They use neither `print` nor Textual.
- The interface (`tui/`) and the command line (`cli.py`) call those functions. Each calculation is written only once.
- The maths is not programmed by hand: SymPy, NumPy, SciPy, CoolProp and Pint do it.
- Anyone who knows basic Python should be able to read the code. Do not use classes where a function is enough, or abstractions "just in case".
- The code is written in Spanish (comments, commits and the texts the user sees) with English names for functions and variables. If you do not speak Spanish, open the pull request in English and we will sort out the texts together.

## New features

From v1.0 on, features are frozen: something new is added only if a course or a user asks for it. Before writing code, open an [issue](https://github.com/Dacongan/sextant/issues) and say what you need it for. Bug fixes need none of this.

A change that breaks `.sx` sheets or shortcut names raises the major version and is announced in `CHANGELOG.md`.

## Adding a module

1. Create a branch: `git checkout -b mod/<module>`.
2. Create `src/sextant/modules/<module>.py`. Use `modules/phasors.py` as an example:

   ```python
   """Qué hace el módulo, en una línea."""

   from sextant.i18n import tr

   CATEGORY = "Complejos"
   CATEGORY_ORDER = 30


   def polar(z: complex) -> tuple[float, float]:
       """Binómica → polar (módulo, ángulo en grados)"""
       ...
   ```

   - `CATEGORY` is its category in the function menu (`Ctrl+F` in the Sheet) and `CATEGORY_ORDER` its position. The numbers go in tens, so that a category can be placed between two others. See which ones are taken with `grep -n CATEGORY_ORDER src/sextant/modules/*.py`.
   - The menu generates the form of each function on its own: the **one-line docstring** is its description and each parameter is a box. There is no need to touch `tui/`.
   - Angles are in degrees for the user and in radians only inside.
   - Errors are raised as `ValueError(tr("mensaje en español"))`.
3. **How results are shown.** `src/sextant/format.py` already knows how to show numbers, complex numbers, SymPy expressions, lists, tuples, dictionaries and Pint quantities. If your module only returns those, there is nothing else to do.

   If it returns results of its own (for example, a `SimpleNamespace` with a state or a table), their format goes in a separate file, `src/sextant/modules/<module>_format.py`, with a function `format_result(value) -> str | None`: it returns the text if the value belongs to your module and `None` if it does not. Use `modules/thermo_format.py` as an example.

   - `format.py` finds the `*_format.py` files on its own. There is no need to touch the core.
   - Recognize your results by attributes that no other module has. A test checks that each result is claimed by a single `*_format.py`.
   - So that everything looks the same, use the helpers in `format.py`: `number` (5 significant figures), `cell` (table value, or — if missing), `unit_of` and `quantity_text` (units) and `columns` (aligned text table).
4. **Fast start**: SymPy, NumPy, SciPy and CoolProp are imported *inside* the function, not at the top of the file. Do not import them in the `*_format.py` either.
5. Write `tests/test_<module>.py` with cases of known values (for example, from tables or textbooks).
6. For a function to be used in the Sheet, it has to be in `SHORTCUTS`, in `evaluator.py`. That is a change to the core and goes in a separate `core/` branch.

## Both languages

Sextant works in English and Spanish. In the code, each text the user sees is written in Spanish inside `tr(...)`:

```python
raise ValueError(tr("El paso h debe ser positivo, no {}.").format(h))
```

- The English version goes in `src/sextant/english.py`, with the same `{}`. The text has to be a whole sentence, not one built from pieces.
- Docstrings of functions in the menu and of commands also have their translation there.
- If a shortcut has a Spanish name, add the English one to `ENGLISH_NAMES`, in `src/sextant/names.py`. Both always work.
- The words in `data/*.csv` are translated in `src/sextant/data_english.py`.
- `pytest tests/test_i18n.py` says which texts are missing.
- The documentation is in `docs/` (Spanish) and `docs/en/` (English). A change in one goes in the other too.

## Before merging

- `pytest -q` passes.
- One branch touches a single module.
- Small commits, in Spanish and in the imperative: "Añade módulo de estadística".
- No new dependencies without discussing it first. All of them must install with `pip` without compiling anything.

## Data

Every value in `data/*.csv` comes from a source cited in its row. If a value is missing, the cell is left empty: it is not filled in from memory.
