# Cómo contribuir

## Idea general

- Las funciones de `src/sextant/modules/` son **funciones puras**: reciben datos y devuelven resultados. No usan `print` ni Textual.
- La interfaz (`tui/`) y la línea de comandos (`cli.py`) llaman a esas funciones. Cada cálculo se escribe una sola vez.
- Las matemáticas no se programan a mano: se usan SymPy, NumPy, SciPy, CoolProp y Pint.
- El código debe poder leerlo cualquiera que sepa Python básico. No uses clases si basta una función, ni abstracciones "por si acaso".

## Añadir un módulo

1. Crea una rama: `git checkout -b mod/<módulo>`.
2. Crea `src/sextant/modules/<módulo>.py`. Usa `modules/phasors.py` como ejemplo:

   ```python
   """Qué hace el módulo, en una línea."""

   TAB_NAME = "Nombre de la pestaña"


   def polar(z: complex) -> tuple[float, float]:
       """Binómica → polar (módulo, ángulo en grados)"""
       ...
   ```

   - `TAB_NAME` basta para que el módulo tenga su propia pestaña en la interfaz. No hay que tocar `tui/`.
   - Cada función pública (las que no empiezan por `_`) aparece en la pestaña como un formulario:
     - el **docstring de una línea**, en español, es su título;
     - los **type hints** se muestran como ayuda en cada casilla;
     - un parámetro `*args` se pide en una sola casilla, con valores separados por comas.
   - Los nombres de funciones y variables van en inglés; el texto que ve el usuario, en español.
   - Los ángulos se dan en grados hacia el usuario y en radianes solo por dentro.
   - Los errores se lanzan como `ValueError("mensaje en español")`.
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
   - El formato va aparte, y no dentro del módulo, porque cada función pública del módulo sale como formulario en su pestaña.
4. **Arranque rápido**: SymPy, NumPy, SciPy y CoolProp se importan *dentro* de la función, no al principio del archivo. Tampoco los importes en el `*_format.py`.
5. Escribe `tests/test_<módulo>.py` con casos de valores conocidos (por ejemplo, de tablas o de libros de texto).
6. Si quieres un atajo en la caja Calc (como `pol` o `par`), pide que se añada a `SHORTCUTS` en `evaluator.py`. Eso es un cambio del núcleo y va en una rama `core/` aparte.

## Antes de fusionar

- `pytest -q` en verde.
- Una rama toca un solo módulo.
- Commits pequeños, en español y en imperativo: "Añade módulo de estadística".
- Sin dependencias nuevas sin hablarlo antes. Todas deben instalarse con `pip` sin compilar nada.

## Datos

Cada valor de `data/*.csv` sale de una fuente citada en la columna `source`. Si falta un dato, la celda se deja vacía: no se completa de memoria.
