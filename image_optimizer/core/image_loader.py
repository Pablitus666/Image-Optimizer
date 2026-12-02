"""Carga y valida archivos de imagen de entrada usando Pillow."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, UnidentifiedImageError

from .image_metadata import ImageMetadata

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".avif"}


def is_supported_extension(
    path: Path | str,
    extensions: set[str] | None = None,
) -> bool:
    """Devuelve True si la extensión del archivo es compatible.

    Si se proporciona ``extensions`` se usa ese conjunto; de lo contrario se
    usa el conjunto por defecto del módulo.
    """
    if extensions is None:
        extensions = SUPPORTED_EXTENSIONS
    return Path(path).suffix.lower() in extensions


def _extract_icc_profile(image: Image.Image) -> bytes | None:
    """Extrae el perfil ICC incrustado en la imagen, si existe."""
    try:
        icc = image.info.get("icc_profile")
        if icc:
            return bytes(icc)
    except Exception:
        pass
    return None


def _extract_exif(image: Image.Image) -> bytes | None:
    """Extrae los metadatos EXIF de la imagen, si existen.

    Devuelve los bytes EXIF tal como los proporciona Pillow, o None si no
    hay datos EXIF disponibles.
    """
    try:
        exif = image.getexif()
        if exif:
            return exif.tobytes()
    except Exception:
        pass
    return None


def load_image(path: Path | str) -> tuple[Image.Image, ImageMetadata]:
    """Abre una imagen y devuelve el objeto PIL junto con sus metadatos.

    Lanza ``ValueError`` si el archivo no existe o no es una imagen válida.
    """
    image_path = Path(path)
    if not image_path.exists():
        raise FileNotFoundError(f"El archivo no existe: {image_path}")
    if not is_supported_extension(image_path):
        raise ValueError(
            f"Extensión no soportada: {image_path.suffix}. "
            f"Soportadas: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )
    try:
        image = Image.open(image_path)
        image.load()  # Fuerza la carga para detectar archivos corruptos cuanto antes
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError(f"No se pudo abrir la imagen '{image_path}': {exc}") from exc

    metadata = ImageMetadata(
        path=image_path,
        format=image.format or image_path.suffix.lstrip(".").upper(),
        width=image.width,
        height=image.height,
        size_bytes=image_path.stat().st_size,
        mode=image.mode,
        icc_profile=_extract_icc_profile(image),
        exif=_extract_exif(image),
    )
    return image, metadata
