"""Validación de archivos de imagen generados."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, UnidentifiedImageError


def is_valid_image(path: Path | str) -> bool:
    """Devuelve True si el archivo se puede abrir como imagen válida."""
    try:
        with Image.open(path) as image:
            image.load()
        return True
    except (UnidentifiedImageError, OSError, ValueError):
        return False


def validate_output_file(
    path: Path | str,
    expected_format: str = "WEBP",
    expected_width: int | None = None,
    expected_height: int | None = None,
) -> bool:
    """Valida que el archivo de salida exista, sea una imagen válida del formato
    esperado y (opcionalmente) tenga las dimensiones esperadas."""
    output_path = Path(path)
    if not output_path.exists() or output_path.stat().st_size <= 0:
        return False
    try:
        with Image.open(output_path) as image:
            image.load()
            if image.format != expected_format:
                return False
            if expected_width is not None and image.width != expected_width:
                return False
            if expected_height is not None and image.height != expected_height:
                return False
        return True
    except (UnidentifiedImageError, OSError, ValueError):
        return False
