"""Clase base abstracta para motores de salida de imágenes.

Define el contrato común que todos los motores deben implementar. La lógica
común de corrección de orientación EXIF y redimensionamiento proporcional vive
aquí para evitar duplicación entre motores.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from PIL import Image, ImageOps

from ..profiles.profile import Variant


class ImageEngine(ABC):
    """Interfaz común para motores de codificación de salida.

    Cada motor implementa la preparación de modo de color, el guardado y la
    validación para un formato de salida concreto.
    """

    FORMAT_NAME: str = ""
    OUTPUT_EXTENSION: str = ""

    # ------------------------------------------------------------------ #
    # API pública
    # ------------------------------------------------------------------ #
    def optimize(
        self,
        image: Image.Image,
        variant: Variant,
    ) -> tuple[Image.Image, int, int]:
        """Aplica orientación EXIF, prepara el modo de color y redimensiona
        proporcionalmente sin ampliar. Devuelve (imagen, ancho, alto).

        La preparación de modo es específica de cada motor (_prepare_mode).
        La orientación y el redimensionamiento son comunes.
        """
        # Registrar únicamente los objetos intermedios creados por esta
        # operación. La imagen fuente pertenece al llamador y nunca se cierra
        # desde el motor.
        owned: list[Image.Image] = []
        final_image: Image.Image | None = None
        try:
            transposed = ImageOps.exif_transpose(image)
            if transposed is not image:
                owned.append(transposed)

            prepared = self._prepare_mode(transposed)
            if prepared is not transposed and prepared is not image:
                owned.append(prepared)

            resized, width, height = self._resize_proportional(
                prepared, variant.max_width, variant.max_height
            )
            if resized is not prepared and resized is not image:
                owned.append(resized)

            final_image = resized
            return final_image, width, height
        finally:
            # Los objetos intermedios dejan de ser necesarios después de
            # producir la imagen final. La final se libera en Processor.
            seen: set[int] = set()
            for temporary in owned:
                identity = id(temporary)
                if identity in seen or temporary is final_image:
                    continue
                seen.add(identity)
                temporary.close()

    @abstractmethod
    def _prepare_mode(self, image: Image.Image) -> Image.Image:
        """Convierte la imagen al modo de color apropiado para el formato."""
        ...

    @abstractmethod
    def save(
        self,
        image: Image.Image,
        output_path: Path | str,
        quality: int,
        method: int,
        **kwargs,
    ) -> None:
        """Guarda la imagen en el formato del motor."""
        ...

    @abstractmethod
    def validate_output(
        self,
        path: Path | str,
        expected_width: int | None = None,
        expected_height: int | None = None,
    ) -> bool:
        """Valida que el archivo de salida sea válido para este formato."""
        ...

    @classmethod
    def get_format_name(cls) -> str:
        return cls.FORMAT_NAME

    @classmethod
    def get_output_extension(cls) -> str:
        return cls.OUTPUT_EXTENSION

    # ------------------------------------------------------------------ #
    # Lógica común (sin depender del formato)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _resize_proportional(
        image: Image.Image,
        max_width: int | None,
        max_height: int | None,
    ) -> tuple[Image.Image, int, int]:
        """Redimensiona manteniendo la proporción. Nunca amplía."""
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
