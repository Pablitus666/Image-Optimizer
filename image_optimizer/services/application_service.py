"""Capa de servicio de aplicación.

Encapsula la orquestación completa del procesamiento de imágenes:
carga, motor, validación y generación de resultados estructurados.

Tanto la CLI como la futura GUI PySide6 consumen esta capa. No contiene
código de interfaz ni dependencias visuales.

El procesamiento es compatible con cancelación cooperativa mediante
``threading.Event`` y notifica el progreso a través de un callback opcional
que incluye información a nivel de lote.
"""

from __future__ import annotations

from pathlib import Path
from threading import Event
from typing import Callable

from ..core.processor import BatchResult, ImageResult, Processor
from ..engines.engine_manager import EngineManager
from ..io.file_scanner import scan_images, validate_extensions
from ..profiles.profile_manager import ProfileManager
from ..reports.report_generator import generate_csv, print_summary


class ApplicationService:
    """Servicio de aplicación para optimización de imágenes por lotes.

    Proporciona una API limpia y desacoplada de la interfaz para:
    - Listar perfiles disponibles.
    - Listar formatos de salida disponibles.
    - Procesar un lote de imágenes con un perfil y formato de salida.
    - Generar el informe CSV y el resumen por consola.
    - Solicitar cancelación cooperativa del procesamiento en curso.

    El progreso del lote se notifica mediante un callback opcional
    (``progress_callback``) que recibe un diccionario con información de
    avance general del lote, permitiendo a la GUI mostrar progreso sin
    acoplarse al motor.
    """

    def __init__(
        self,
        config: dict,
        engine_manager: EngineManager | None = None,
        processor: Processor | None = None,
    ) -> None:
        self.config = config or {}
        self.engine_manager = engine_manager or EngineManager()
        self.processor = processor or Processor(self.engine_manager)
        self.profile_manager = ProfileManager(config)
        self._cancel_event: Event | None = None

    # ------------------------------------------------------------------ #
    # Cancelación
    # ------------------------------------------------------------------ #
    def request_cancel(self) -> None:
        """Solicita la cancelación del procesamiento en curso.

        El procesador comprobará el evento entre archivos y variantes y se
        detendrá de forma cooperativa sin interrumpir escrituras activas.
        """
        if self._cancel_event is None:
            self._cancel_event = Event()
        self._cancel_event.set()
        self.processor.set_cancel_event(self._cancel_event)

    def reset_cancel(self) -> None:
        """Restablece el estado de cancelación para un nuevo lote."""
        self._cancel_event = None
        self.processor.set_cancel_event(None)

    # ------------------------------------------------------------------ #
    # Consultas
    # ------------------------------------------------------------------ #
    def list_profiles(self) -> list[tuple[str, str]]:
        """Devuelve lista de (nombre, descripción) de perfiles disponibles."""
        return self.profile_manager.list_profiles_with_descriptions()

    def list_output_formats(self) -> list[str]:
        """Devuelve los nombres de formato de salida disponibles."""
        return self.engine_manager.list_formats()

    # ------------------------------------------------------------------ #
    # Procesamiento por lotes
    # ------------------------------------------------------------------ #
    def process_batch(
        self,
        input_dir: Path | str,
        output_dir: Path | str,
        profile_name: str,
        output_format: str = "webp",
        profile_overrides: dict | None = None,
        metadata_options: dict | None = None,
        progress_callback: Callable[[dict], None] | None = None,
        selected_files: list[Path | str] | None = None,
    ) -> BatchResult:
        """Procesa todas las imágenes compatibles de una carpeta.

        Parámetros:
            input_dir: carpeta de entrada.
            output_dir: carpeta de salida.
            profile_name: nombre del perfil de optimización.
            output_format: formato de salida ("webp", "jpeg", "png").
            profile_overrides: sobrescrituras de parámetros para el perfil
                (útil para perfiles custom desde la CLI).
            metadata_options: opciones de metadatos de la GUI; sobrescriben
                las opciones predeterminadas de config.json para este lote.
            progress_callback: función opcional llamada tras procesar cada
                imagen. Recibe un diccionario con claves:
            selected_files: lista explícita de archivos que se deben procesar.
                Si es None, se escanea input_dir (comportamiento de carpeta/CLI).
                ``current_file``, ``file_index``, ``total_files``,
                ``completed_files``, ``results``, ``cancelled``.

        Devuelve un :class:`BatchResult` con todos los ImageResult y el
        estado de cancelación.
        """
        input_dir = Path(input_dir)
        output_dir = Path(output_dir)

        # Obtener el perfil (con sobrescrituras opcionales)
        profile = self.profile_manager.get(profile_name, **(profile_overrides or {}))

        # Protecciones desde config
        protections = self.config.get("protections", {})
        jpeg_options = self.config.get("jpeg", {})
        effective_metadata_options = dict(self.config.get("metadata", {}) or {})
        if metadata_options:
            effective_metadata_options.update(metadata_options)

        # Extensiones de entrada desde config
        extensions = validate_extensions(self.config.get("input_extensions"))

        # Si la GUI proporciona una selección explícita, procesar únicamente
        # esos archivos. El escaneo de carpeta se conserva para CLI y para
        # selecciones explícitas de carpetas.
        if selected_files is not None:
            allowed = set(extensions)
            images = []
            seen: set[Path] = set()
            for item in selected_files:
                path = Path(item).expanduser()
                if not path.is_absolute():
                    path = input_dir / path
                try:
                    path = path.resolve(strict=True)
                except (OSError, RuntimeError):
                    continue
                if (path.is_file() and path.suffix.lower() in allowed
                        and path not in seen):
                    images.append(path)
                    seen.add(path)
        else:
            images = scan_images(input_dir, extensions=extensions)

        # Asignar evento de cancelación al procesador (si existe uno activo)
        if self._cancel_event is not None:
            self.processor.set_cancel_event(self._cancel_event)

        batch_result = self.processor.process_batch(
            images,
            output_dir,
            profile,
            output_format=output_format,
            protections=protections,
            jpeg_options=jpeg_options,
            metadata_options=effective_metadata_options,
            progress_callback=progress_callback,
        )

        return batch_result

    def generate_report(
        self, results: list[ImageResult], output_path: Path | str
    ) -> Path:
        """Genera el informe CSV del lote y devuelve su ruta."""
        return generate_csv(results, output_path)

    def print_summary(self, results: list[ImageResult]) -> None:
        """Imprime el resumen del lote por consola."""
        print_summary(results)
