# Cómo contribuir

[Read in English](https://github.com/Dacongan/sextant/blob/main/CONTRIBUTING.md)

## Idea general

- Las funciones de `src/sextant/modules/` son **funciones puras**: reciben datos y devuelven resultados. No usan `print` ni Textual.
- La interfaz (`tui/`) y la línea de comandos (`cli.py`) llaman a esas funciones. Cada cálculo se escribe una sola vez.
- Las matemáticas no se programan a mano: se usan SymPy, NumPy, SciPy, CoolProp y Pint.
- El código debe poder leerlo cualquiera que sepa Python básico. No uses clases si basta una función, ni abstracciones "por si acaso".

## Funciones nuevas

Desde la v1.0, las funciones están congeladas: solo se añade algo nuevo si lo pide una asignatura o un usuario. Antes de escribir código, abre un [issue](https://github.com/Dacongan/sextant/issues) y cuenta para qué lo necesitas. Las correcciones de fallos no necesitan nada de esto.

Un cambio que rompa hojas `.sx` o nombres de atajos sube la versión mayor y se avisa en el `CHANGELOG.md`.

## Añadir un módulo

1. Crea una rama: `git checkout -b mod/<módulo>`.
2. Crea `src/sextant/modules/<módulo>.py`. Usa `modules/phasors.py` como ejemplo:

   ```python
   """Qué hace el módulo, en una línea."""

   from sextant.i18n import tr

   CATEGORY = "Complejos"
   CATEGORY_ORDER = 30


   def polar(z: complex) -> tuple[float, float]:
       """Binómica → polar (módulo, ángulo en grados)"""
       ...
   ```

   - `CATEGORY` es su categoría en el menú de funciones (`Ctrl+F` en la Hoja) y `CATEGORY_ORDER`, su posición. Los números van de 10 en 10 para poder meter una categoría entre dos. Mira los que ya están ocupados con `grep -n CATEGORY_ORDER src/sextant/modules/*.py`.
   - El menú genera solo el formulario de cada función: el **docstring de una línea** es su descripción y cada parámetro es una casilla. No hay que tocar `tui/`.
   - Los nombres de funciones y variables van en inglés; el texto que ve el usuario, en español y dentro de `tr(...)` (ver «Los dos idiomas»).
   - Los ángulos se dan en grados hacia el usuario y en radianes solo por dentro.
   - Los errores se lanzan como `ValueError(tr("mensaje en español"))`.
3. **Cómo se muestran los resultados.** `src/sextant/format.py` ya sabe mostrar números, complejos, expresiones de SymPy, listas, tuplas, diccionarios y cantidades de Pint. Si tu módulo solo devuelve eso, no tienes que hacer nada más.

   Si devuelve resultados propios (por ejemplo, un `SimpleNamespace` con un estado o una tabla), su formato va en un archivo aparte, `src/sextant/modules/<módulo>_format.py`. Ese archivo tiene una función `format_result(value) -> str | None`: devuelve el texto si el valor es de tu módulo y `None` si no lo es. Usa `modules/thermo_format.py` como ejemplo:

   ```python
   """Cómo se muestran los resultados de stats.py."""

   from types import SimpleNamespace

   from sextant.format import cell, columns, quantity_text


   def format_result(value) -> str | None:
       """Texto de un intervalo de confianza; None si el valor no es de stats.py."""
       if not (isinstance(value, SimpleNamespace) and hasattr(value, "confidence")):
           return None
       ...
   ```

   - `format.py` busca solo los archivos `*_format.py` (en orden alfabético) y les pasa lo que no es un tipo genérico. No hay que tocar el núcleo.
   - Reconoce tus resultados por atributos que no tenga ningún otro módulo. Un test comprueba que cada resultado lo reclama un solo `*_format.py`.
   - Para que todo se vea igual, usa los ayudantes de `format.py`: `number` (5 cifras significativas), `cell` (valor de tabla, o — si falta), `unit_of` y `quantity_text` (unidades en notación de clase) y `columns` (tabla de texto alineada).
   - El formato va aparte, y no dentro del módulo, para que el cálculo no sepa nada de cómo se muestra.
4. **Arranque rápido**: SymPy, NumPy, SciPy y CoolProp se importan *dentro* de la función, no al principio del archivo. Tampoco los importes en el `*_format.py`.
5. Escribe `tests/test_<módulo>.py` con casos de valores conocidos (por ejemplo, de tablas o de libros de texto).
6. Para que una función se use en la Hoja (como `pol` o `par`), tiene que estar en `SHORTCUTS`, en `evaluator.py`. Eso es un cambio del núcleo y va en una rama `core/` aparte.

## Los dos idiomas

Sextant funciona en español y en inglés. En el código, cada texto que ve el usuario se escribe en español dentro de `tr(...)`:

```python
raise ValueError(tr("El paso h debe ser positivo, no {}.").format(h))
```

- La versión en inglés va en `src/sextant/english.py`, con los mismos `{}`. El texto tiene que ser una frase completa, no montada a trozos.
- Los docstrings de las funciones del menú y de los comandos también tienen ahí su traducción.
- Si un atajo tiene nombre español, añade el inglés a `ENGLISH_NAMES`, en `src/sextant/names.py`. Los dos valen siempre.
- Las palabras de `data/*.csv` se traducen en `src/sextant/data_english.py`.
- `pytest tests/test_i18n.py` dice qué textos faltan.
- La documentación está en `docs/` (español) y en `docs/en/` (inglés). Un cambio en una va también en la otra.

## Antes de fusionar

- `pytest -q` en verde.
- Una rama toca un solo módulo.
- Commits pequeños, en español y en imperativo: "Añade módulo de estadística".
- Sin dependencias nuevas sin hablarlo antes. Todas deben instalarse con `pip` sin compilar nada.

## Datos

Cada valor de `data/*.csv` sale de una fuente citada en su fila. Si falta un dato, la celda se deja vacía: no se completa de memoria.
