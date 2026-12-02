"""Motor de salida PNG basado en Pillow.

Compresión sin pérdida, conservación de transparencia, conservación de modos
de color cuando sea posible y tratamiento correcto de imágenes paletizadas.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from ..profiles.profile import Variant
from .base import ImageEngine


class PngEngine(ImageEngine):
    """Motor PNG. Compresión sin pérdida con conservación de transparencia."""

    FORMAT_NAME = "png"
    OUTPUT_EXTENSION = ".png"

    # ------------------------------------------------------------------ #
    # Preparación de modo
    # ------------------------------------------------------------------ #
    def _prepare_mode(self, image: Image.Image) -> Image.Image:
        """Conserva el modo original cuando es posible (RGBA, RGB, P).

        Solo se convierte cuando el modo no es adecuado para PNG.
        """
        if image.mode == "LA":
            return image.convert("RGBA")
        if image.mode in ("RGBA", "RGB", "P"):
            return image
        if image.mode == "1":
            return image.convert("L")
        if image.mode == "L":
            return image
        return image.convert("RGB")

    # ------------------------------------------------------------------ #
    # Guardado
    # ------------------------------------------------------------------ #
    def save(
        self,
        image: Image.Image,
        output_path: Path | str,
        quality: int,
        method: int,
        optimize: bool = True,
        icc_profile: bytes | None = None,
        exif: bytes | None = None,
        **_kwargs,
    ) -> None:
        """Guarda la imagen como PNG.

        Parámetros:
            optimize: si True, aplica optimización de compresión PNG.
            icc_profile: bytes del perfil ICC a incrustar.
            exif: bytes EXIF a incrustar.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # method (0-6) se mapea a compress_level (0-9) de Pillow para PNG
        compress_level = max(0, min(9, method * 9 // 6)) if method else 6

        save_kwargs = {
            "format": self.FORMAT_NAME.upper(),
            "compress_level": compress_level,
            "optimize": optimize,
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
        """Valida que el archivo sea un PNG válido."""
        output_path = Path(path)
        if not output_path.exists() or output_path.stat().st_size <= 0:
            return False
        try:
            with Image.open(output_path) as image:
                image.load()
                if image.format != "PNG":
                    return False
                if expected_width is not None and image.width != expected_width:
                    return False
                if expected_height is not None and image.height != expected_height:
                    return False
            return True
        except Exception:
            return False
