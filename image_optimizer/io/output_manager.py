"""Gestión de rutas de salida y prevención de sobrescrituras accidentales.

La extensión de archivo depende del formato de salida seleccionado
(.webp, .jpg, .png, .avif cuando esté disponible).
"""

from __future__ import annotations

from pathlib import Path

from ..engines.engine_manager import EngineManager
from ..utils.file_utils import sanitize_stem, unique_path


class OutputManager:
    def __init__(self, engine_manager: EngineManager | None = None) -> None:
        self.engine_manager = engine_manager or EngineManager()

    @staticmethod
    def get_output_path(
        input_path: Path | str,
        output_dir: Path | str,
        suffix: str = "",
        output_format: str = "webp",
        engine_manager: EngineManager | None = None,
    ) -> Path:
        """Calcula la ruta de salida para una imagen procesada.

        El nombre se construye a partir del stem del archivo original más el
        sufijo de la variante y la extensión correspondiente al formato de
        salida. Si ya existe, se añade _1, _2... para evitar sobrescribir.
        """
        input_path = Path(input_path)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        mgr = engine_manager or EngineManager()
        extension = mgr.get_extension(output_format)

        stem = sanitize_stem(input_path.stem)
        name = f"{stem}{suffix}{extension}"
        candidate = output_dir / name
        return unique_path(candidate)
