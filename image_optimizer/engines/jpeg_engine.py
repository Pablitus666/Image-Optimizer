"""Motor de salida JPEG/JPG basado en Pillow.

Soporta calidad configurable, submuestreo cromático, modo progresivo y
conversión controlada de imágenes con transparencia (RGBA/P) sobre un fondo
configurable. Nunca descarta la transparencia silenciosamente.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from ..profiles.profile import Variant
from .base import ImageEngine


class JPEngine(ImageEngine):
    """Motor JPEG. Convierte RGBA a RGB sobre un fondo antes de guardar."""

    FORMAT_NAME = "jpeg"
    OUTPUT_EXTENSION = ".jpg"

    def __init__(
        self,
        background_color: tuple[int, int, int] = (255, 255, 255),
        subsampling: str = "4:2:0",
        progressive: bool = False,
    ) -> None:
        self.background_color = background_color
        self.subsampling = subsampling
        self.progressive = progressive

    # ------------------------------------------------------------------ #
    # Preparación de modo
    # ------------------------------------------------------------------ #
    def _prepare_mode(self, image: Image.Image) -> Image.Image:
        """Convierte la imagen a RGB. RGBA/P se componen sobre el fondo."""
        if image.mode == "RGBA":
            return self._composite_on_background(image)
        if image.mode == "LA":
            rgba = image.convert("RGBA")
            try:
                return self._composite_on_background(rgba)
            finally:
                rgba.close()
        if image.mode == "P":
            if "transparency" in image.info:
                rgba = image.convert("RGBA")
                try:
                    return self._composite_on_background(rgba)
                finally:
                    rgba.close()
            return image.convert("RGB")
        return image.convert("RGB")

    def _composite_on_background(self, image: Image.Image) -> Image.Image:
        """Compone una imagen RGBA sobre un fondo de color sólido y devuelve RGB.

        Nunca descarta la transparencia silenciosamente: la combina con el
        fondo configurado.
        """
        background = Image.new("RGB", image.size, self.background_color)
        alpha = None
        try:
            alpha = image.getchannel("A")
            background.paste(image, mask=alpha)
            return background
        except Exception:
            background.close()
            raise
        finally:
            if alpha is not None:
                alpha.close()

    # ------------------------------------------------------------------ #
    # Guardado
    # ------------------------------------------------------------------ #
    def save(
        self,
        image: Image.Image,
        output_path: Path | str,
        quality: int,
        method: int,
        background_color: tuple[int, int, int] | None = None,
        subsampling: str | None = None,
        progressive: bool | None = None,
        icc_profile: bytes | None = None,
        exif: bytes | None = None,
        **_kwargs,
    ) -> None:
        """Guarda la imagen como JPEG.

        Parámetros:
            background_color: color de fondo para composiciones RGBA (sobrescribe
                              el del constructor).
            subsampling: "4:2:0", "4:2:2", "4:4:4" o "4:1:1".
            progressive: si True, genera JPEG progresivo.
            icc_profile: bytes del perfil ICC a incrustar.
            exif: bytes EXIF a incrustar.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        bg = background_color if background_color is not None else self.background_color
        sub = subsampling if subsampling is not None else self.subsampling
        prog = progressive if progressive is not None else self.progressive

        # Mapear subsampling a valores enteros de Pillow (-1, 0, 1, 2)
        subsampling_map = {
            "4:2:0": 2,
            "4:2:2": 1,
            "4:4:4": 0,
            "4:1:1": 3,
        }
        pillow_subsampling = subsampling_map.get(sub, 2)

        save_kwargs = {
            "format": self.FORMAT_NAME.upper(),
            "quality": max(0, min(100, quality)),
            "subsampling": pillow_subsampling,
            "progressive": prog,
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
        """Valida que el archivo sea un JPEG válido."""
        output_path = Path(path)
        if not output_path.exists() or output_path.stat().st_size <= 0:
            return False
        try:
            with Image.open(output_path) as image:
                image.load()
                if image.format != "JPEG":
                    return False
                if expected_width is not None and image.width != expected_width:
                    return False
                if expected_height is not None and image.height != expected_height:
                    return False
            return True
        except Exception:
            return False
