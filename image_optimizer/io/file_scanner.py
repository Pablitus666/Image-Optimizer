"""Escáner de carpetas para encontrar imágenes compatibles.

Las extensiones admitidas se leen de la configuración (config.json) y se
normalizan aquí para evitar duplicar la lista en distintos módulos.
"""

from __future__ import annotations

from pathlib import Path

from ..core.image_loader import SUPPORTED_EXTENSIONS, is_supported_extension


def normalize_extensions(extensions: list[str] | tuple[str, ...] | None) -> set[str]:
    """Normaliza una lista de extensiones a minúsculas con punto inicial.

    Acepta extensiones con o sin punto (".jpg" o "jpg") y devuelve un conjunto
    siempre con punto y en minúsculas, listo para comparar con Path.suffix.
    Si ``extensions`` es None o vacío, se usa el conjunto por defecto.
    """
    default = {e.lower() for e in SUPPORTED_EXTENSIONS}
    if not extensions:
        return default

    normalized: set[str] = set()
    for ext in extensions:
        if not isinstance(ext, str) or not ext.strip():
            raise ValueError(f"Extensión inválida en la configuración: {ext!r}")
        ext = ext.strip().lower()
        if not ext.startswith("."):
            ext = "." + ext
        normalized.add(ext)
    return normalized


def validate_extensions(extensions: list[str] | tuple[str, ...] | None) -> set[str]:
    """Valida y normaliza las extensiones de la configuración.

    Envuelve :func:`normalize_extensions` con un mensaje claro para el usuario.
    """
    try:
        return normalize_extensions(extensions)
    except ValueError as exc:
        raise ValueError(f"Configuración de extensiones inválida: {exc}") from exc


def scan_images(
    input_dir: Path | str,
    extensions: set[str] | None = None,
    recursive: bool = True,
) -> list[Path]:
    """Devuelve la lista ordenada de archivos de imagen compatibles en el directorio.

    ``extensions`` es el conjunto de extensiones normalizadas (con punto y en
    minúsculas) a aceptar. Si se omite, se usan las extensiones por defecto.
    """
    input_dir = Path(input_dir)
    if not input_dir.exists():
        raise FileNotFoundError(f"La carpeta de entrada no existe: {input_dir}")
    if not input_dir.is_dir():
        raise NotADirectoryError(f"La ruta de entrada no es una carpeta: {input_dir}")

    if extensions is None:
        extensions = SUPPORTED_EXTENSIONS

    pattern = "**/*" if recursive else "*"
    found: list[Path] = []
    for path in input_dir.glob(pattern):
        if path.is_file() and is_supported_extension(path, extensions):
            found.append(path)
    return sorted(found)
