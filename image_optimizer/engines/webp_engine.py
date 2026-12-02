"""Motor de salida WebP basado en Pillow.

Soporta compresión con pérdida y sin pérdida, conservación de transparencia,
gestión de perfiles ICC y metadatos EXIF cuando es posible.
"""

from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

from PIL import Image

from ..profiles.profile import Variant
from .base import ImageEngine


class WebPEngine(ImageEngine):
    """Motor WebP. Calidad y método de compresión configurables."""

    FORMAT_NAME = "webp"
    OUTPUT_EXTENSION = ".webp"

    # ------------------------------------------------------------------ #
    # Preparación de modo
    # ------------------------------------------------------------------ #
    def _prepare_mode(self, image: Image.Image) -> Image.Image:
        """Deja la imagen en RGB o RGBA según tenga transparencia."""
        if image.mode in ("RGBA", "LA"):
            if image.mode == "LA":
                image = image.convert("RGBA")
            return image
        if image.mode == "P" and "transparency" in image.info:
            return image.convert("RGBA")
        return image.convert("RGB")

    # ------------------------------------------------------------------ #
    # Guardado
    # ------------------------------------------------------------------ #
    def save(
        self,
        image: Image.Image,
        output_path: Path | str | BinaryIO,
        quality: int,
        method: int,
        lossless: bool = False,
        icc_profile: bytes | None = None,
        exif: bytes | None = None,
        **_kwargs,
    ) -> None:
        """Guarda la imagen como WebP.

        Parámetros:
            lossless: si True, usa compresión sin pérdida.
            icc_profile: bytes del perfil ICC a incrustar.
            exif: bytes EXIF a incrustar.
        """
        # Pillow acepta rutas y objetos binarios seekable. El soporte de
        # streams permite al Processor evaluar calidades adaptativas sin
        # reescribir el archivo definitivo en cada intento.
        is_stream = hasattr(output_path, "write") and hasattr(output_path, "seek")
        if not is_stream:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

        save_kwargs = {
            "format": self.FORMAT_NAME.upper(),
            "quality": max(0, min(100, quality)),
            "method": max(0, min(6, method)),
            "lossless": lossless,
        }
        if icc_profile is not None:
            save_kwargs["icc_profile"] = icc_profile
        if exif is not None:
            save_kwargs["exif"] = exif

        image.save(output_path, **save_kwargs)

    # ------------------------------------------------------------------ #
    # Validación
    # ------------------------------------------------------------------ #
    def validate_output(
        self,
        path: Path | str,
        expected_width: int | None = None,
        expected_height: int | None = None,
    ) -> bool:
        """Valida que el archivo sea un WebP válido."""
        output_path = Path(path)
        if not output_path.exists() or output_path.stat().st_size <= 0:
            return False
        try:
            with Image.open(output_path) as image:
                image.load()
                if image.format != "WEBP":
                    return False
                if expected_width is not None and image.width != expected_width:
                    return False
                if expected_height is not None and image.height != expected_height:
                    return False
            return True
        except Exception:
            return False
