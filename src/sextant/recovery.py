"""Copias de recuperación de la Hoja, en ~/.config/sextant/recovery, y de los circuitos y las estructuras, en
sus carpetas circuits y structures: aparte, para que un Sextant sin esos editores no las ofrezca como hojas.

Mientras una hoja tiene cambios sin guardar, su ventana guarda aquí dos archivos:

- <nombre>.json: la copia. Cada vez se sustituye entera, para que un corte a medias no la dañe.
- <nombre>.lock: vacío y bloqueado mientras la ventana está abierta. No se sustituye nunca, porque
  el bloqueo es del archivo abierto y se perdería. El sistema lo suelta si la ventana se cierra
  de golpe, así que una copia sin bloquear es de una hoja que se quedó sin guardar.

Al guardar o descartar la hoja se borran los dos. `lock` es siempre el archivo .lock abierto.
"""

import json
import os
import sys
import time
from pathlib import Path
from typing import BinaryIO, NamedTuple
from uuid import uuid4

from sextant import config
from sextant.i18n import tr
from sextant.sheet import read_sheet, sheet_format


class Copy(NamedTuple):
    path: Path | None   # archivo de la hoja; None si no tenía nombre
    text: str           # lo que había en el editor
    saved: str          # lo que había entonces en el archivo, para saber si ha cambiado
    format: int         # versión del formato .sx
    time: float         # cuándo se hizo la copia


def folder(circuits: bool = False, structures: bool = False) -> Path:
    path = config.CONFIG.parent / "recovery"
    return path / "circuits" if circuits else path / "structures" if structures else path


# --- Bloqueo ---

def take_lock(path: Path) -> BinaryIO | None:
    """Abre y bloquea un archivo .lock; None si lo tiene bloqueado otra ventana."""
    lock = open(path, "ab")
    try:
        if sys.platform == "win32":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock.close()
        return None
    return lock


def new_lock(circuits: bool = False, structures: bool = False) -> BinaryIO:
    """El .lock de una hoja, de un circuito o de una estructura que todavía no tiene copia."""
    where = folder(circuits, structures)
    where.mkdir(parents=True, exist_ok=True)
    lock = take_lock(where / f"{uuid4().hex}.lock")
    if lock is None:
        raise OSError(tr("no se puede bloquear un archivo en {}", where))
    return lock


def release(lock: BinaryIO) -> None:
    """Suelta el bloqueo y conserva la copia."""
    if sys.platform == "win32":
        import msvcrt
        msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
    lock.close()


# --- Copias ---

def copy_file(lock: BinaryIO) -> Path:
    return Path(lock.name).with_suffix(".json")


def write_copy(lock: BinaryIO, path: Path | None, text: str, saved: str) -> None:
    """Guarda la copia: primero en un archivo aparte, que después sustituye al anterior."""
    data = {"path": str(path.absolute()) if path else None, "text": text, "saved": saved,
            "format": sheet_format(text), "time": time.time()}
    file = copy_file(lock)
    new = file.with_suffix(".tmp")
    new.write_text(json.dumps(data), encoding="utf-8")
    new.replace(file)


def read_copy(lock: BinaryIO) -> Copy | None:
    """La copia de un .lock; None si no está o está dañada."""
    try:
        data = json.loads(copy_file(lock).read_text(encoding="utf-8"))
        path = Path(data["path"]) if data["path"] else None
        return Copy(path, str(data["text"]), str(data["saved"]), int(data["format"]),
                    float(data["time"]))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def delete_copy(lock: BinaryIO) -> None:
    """Borra la copia y su .lock. Primero la copia: sin ella, el .lock no vale para nada."""
    try:
        copy_file(lock).unlink(missing_ok=True)
        copy_file(lock).with_suffix(".tmp").unlink(missing_ok=True)
        release(lock)
        Path(lock.name).unlink(missing_ok=True)
    except OSError:
        pass   # sin permiso para borrar: como mucho, se vuelve a ofrecer


# --- Al abrir ---

def file_text(path: Path | None) -> str | None:
    """El texto actual del archivo de la hoja; None si no existe o no se puede leer."""
    try:
        return read_sheet(path)[0] if path else None
    except (OSError, ValueError):   # ValueError: no es texto UTF-8
        return None


def same_text(a: str, b: str) -> bool:
    """Al guardar se añade un salto de línea al final: eso no es un cambio."""
    return a.rstrip("\n") == b.rstrip("\n")


def same_file(a: Path | None, b: Path | None) -> bool:
    if a is None or b is None:
        return a is b
    try:
        return a.samefile(b)
    except OSError:   # alguno no existe
        return a.absolute() == b.absolute()


def file_warning(copy: Copy) -> str | None:
    """Aviso si el archivo de la hoja ya no es el de cuando se hizo la copia; si no, None."""
    if copy.path is None:
        return None
    if not copy.path.exists():
        return tr("El archivo ya no existe: al guardar se vuelve a crear.") if copy.saved else None
    text = file_text(copy.path)
    if text is not None and same_text(text, copy.saved):
        return None
    return tr("El archivo ha cambiado después de esta copia: si la recuperas y la guardas, "
              "se pierden esos cambios.")


def find_copies(path: Path | None = None, circuits: bool = False, structures: bool = False) -> list[tuple[BinaryIO, Copy]]:
    """Las copias que se quedaron sin guardar, de la más nueva a la más antigua.

    Con `path`, solo las de ese archivo. Vienen bloqueadas, para que otra ventana no las
    ofrezca a la vez: quien las pide las suelta con release() o las borra con delete_copy().
    """
    found = []
    try:
        files = list(folder(circuits, structures).glob("*.json"))
    except OSError:
        return []
    for file in files:
        try:
            lock = take_lock(file.with_suffix(".lock"))
        except OSError:
            continue
        if lock is None:
            continue   # su ventana sigue abierta
        copy = read_copy(lock)
        if not file.exists():
            delete_copy(lock)   # su ventana la acaba de guardar o descartar
        elif copy is None or (path is not None and not same_file(copy.path, path)):
            release(lock)
        elif copy.path is not None and same_text(file_text(copy.path) or "", copy.text):
            delete_copy(lock)   # el archivo ya tiene ese texto: no hay nada que recuperar
        else:
            found.append((lock, copy))
    return sorted(found, key=lambda pair: pair[1].time, reverse=True)
