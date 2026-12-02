"""Motor de optimización de imágenes basado en Pillow.

Recibe parámetros genéricos (dimensiones máximas, calidad, método) y no conoce
ningún perfil específico. Cada perfil nuevo se añade sin tocar este motor.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps

from ..profiles.profile import Variant


class PillowEngine:
    """Motor principal. Convierte a WebP, redimensiona proporcionalmente,
    corrige la orientación EXIF y no amplía imágenes pequeñas."""

    OUTPUT_FORMAT = "WEBP"

    # ------------------------------------------------------------------ #
    # API pública
    # ------------------------------------------------------------------ #
    def optimize(
        self,
        image: Image.Image,
        variant: Variant,
    ) -> tuple[Image.Image, int, int]:
        """Aplica orientación EXIF, prepara el modo de color y redimensiona
        proporcionalmente sin ampliar. Devuelve (imagen, ancho, alto)."""
        image = ImageOps.exif_transpose(image)
        image = self._prepare_mode(image)
        image, width, height = self._resize_proportional(
            image, variant.max_width, variant.max_height
        )
        return image, width, height

    def save(
        self,
        image: Image.Image,
        output_path: Path | str,
        quality: int,
        method: int,
    ) -> None:
        """Guarda la imagen como WebP."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        image.save(
            output_path,
            format=self.OUTPUT_FORMAT,
            quality=max(0, min(100, quality)),
            method=max(0, min(6, method)),
        )

    # ------------------------------------------------------------------ #
    # Lógica interna (sin depender de perfiles)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _prepare_mode(image: Image.Image) -> Image.Image:
        """Deja la imagen en RGB o RGBA según tenga transparencia."""
        if image.mode in ("RGBA", "LA"):
            if image.mode == "LA":
                image = image.convert("RGBA")
            return image
        if image.mode == "P" and "transparency" in image.info:
            return image.convert("RGBA")
        return image.convert("RGB")

    @staticmethod
    def _resize_proportional(
        image: Image.Image,
        max_width: int | None,
        max_height: int | None,
    ) -> tuple[Image.Image, int, int]:
        """Redimensiona manteniendo la proporción. Nunca amplía: si la imagen
        ya cabe dentro de los límites, se devuelve sin cambios."""
        width, height = image.size
        if max_width is None and max_height is None:
            return image, width, height

        scale = 1.0
        if max_width is not None and width > max_width:
            scale = min(scale, max_width / width)
        if max_height is not None and height > max_height:
            scale = min(scale, max_height / height)

        if scale < 1.0:
            new_width = max(1, int(round(width * scale)))
            new_height = max(1, int(round(height * scale)))
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            return image, new_width, new_height

        return image, width, height
