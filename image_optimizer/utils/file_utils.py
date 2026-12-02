"""Utilidades para trabajar con nombres de archivo y rutas de forma segura."""

from __future__ import annotations

from pathlib import Path


def sanitize_stem(stem: str) -> str:
    """Devuelve el stem tal cual. Pillow/Windows ya manejan nombres con espacios
    y caracteres especiales; esta función existe para normalizar si es necesario."""
    # Se conserva el nombre original para no perder información. Solo se eliminan
    # caracteres de control que podrían romper la ruta.
    return "".join(ch for ch in stem if ord(ch) >= 32)


def ensure_directory(path: Path | str) -> Path:
    """Crea el directorio (y padres) si no existen y lo devuelve."""
    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def unique_path(candidate: Path) -> Path:
    """Si ``candidate`` ya existe, añade _1, _2... antes de la extensión para
    evitar sobrescribir accidentalmente un archivo previo."""
    candidate = Path(candidate)
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    suffix = candidate.suffix
    parent = candidate.parent
    counter = 1
    while True:
        proposed = parent / f"{stem}_{counter}{suffix}"
        if not proposed.exists():
            return proposed
        counter += 1
