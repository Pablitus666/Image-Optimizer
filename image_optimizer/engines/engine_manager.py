"""Registro y gestor de motores de salida de imágenes.

Permite obtener el motor adecuado para un formato de salida sin acoplar los
perfiles a motores concretos. Los motores se registran por nombre de formato.
"""

from __future__ import annotations

from .base import ImageEngine
from .jpeg_engine import JPEngine
from .png_engine import PngEngine
from .webp_engine import WebPEngine
from PIL import Image

try:
    from .avif_engine import AVIFEngine
    _AVIF_AVAILABLE = Image.registered_extensions().get(".avif") == "AVIF"
except Exception:
    AVIFEngine = None
    _AVIF_AVAILABLE = False


class EngineManager:
    """Gestor de motores de codificación de salida.

    Mantiene un registro de motores disponibles y devuelve el adecuado según
    el nombre del formato solicitado.
    """

    _REGISTRY: dict[str, type[ImageEngine]] = {
        "webp": WebPEngine,
        "jpeg": JPEngine,
        "jpg": JPEngine,
        "png": PngEngine,
    }
    if _AVIF_AVAILABLE and AVIFEngine is not None:
        _REGISTRY["avif"] = AVIFEngine

    def __init__(self) -> None:
        self._instances: dict[str, ImageEngine] = {}

    def list_formats(self) -> list[str]:
        """Devuelve los nombres de formato disponibles, ordenados."""
        return sorted(self._REGISTRY)

    def get_engine(self, format_name: str) -> ImageEngine:
        """Devuelve una instancia del motor para el formato indicado.

        Lanza ``ValueError`` si el formato no está registrado.
        """
        key = format_name.strip().lower()
        if key not in self._REGISTRY:
            available = ", ".join(sorted(self._REGISTRY))
            raise ValueError(
                f"Formato de salida no soportado: '{format_name}'. "
                f"Disponibles: {available}"
            )
        if key not in self._instances:
            self._instances[key] = self._REGISTRY[key]()
        return self._instances[key]

    def register_engine(
        self, format_name: str, engine_class: type[ImageEngine]
    ) -> None:
        """Registra un nuevo motor para un formato de salida.

        Útil para añadir AVIF u otros formatos sin modificar esta clase.
        """
        self._REGISTRY[format_name.strip().lower()] = engine_class

    def get_extension(self, format_name: str) -> str:
        """Devuelve la extensión de salida para el formato indicado."""
        engine = self.get_engine(format_name)
        return engine.get_output_extension()
