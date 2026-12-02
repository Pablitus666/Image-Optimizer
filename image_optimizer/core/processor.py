"""Orquestador de procesamiento.

Orquesta carga, motor de optimización y validación. No depende de la interfaz
ni de los informes; solo devuelve resultados que otros módulos consumen.

Soporta múltiples formatos de salida a través de ImageEngine y aplica
protecciones de calidad (evitar resultados más pesados, detectar imágenes ya
optimizadas, umbral de ahorro mínimo).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from threading import Event
from time import perf_counter
from tempfile import SpooledTemporaryFile
from shutil import copyfileobj

from PIL import Image

from .image_loader import load_image
from .image_validator import validate_output_file
from ..engines.base import ImageEngine
from ..engines.engine_manager import EngineManager
from ..engines.jpeg_engine import JPEngine
from ..io.output_manager import OutputManager
from ..profiles.profile import Profile, Variant
from ..utils.logger import get_logger


@dataclass
class ImageResult:
    """Resultado del procesamiento de una imagen (una variante)."""

    input_path: Path
    output_path: Path | None
    filename: str
    original_width: int
    original_height: int
    original_size: int
    final_width: int
    final_height: int
    final_size: int
    savings_bytes: int
    reduction_percent: float
    profile: str
    variant: str
    status: str  # "ok" | "error" | "skipped" | "cancelled"
    validation_ok: bool
    output_format: str = "webp"
    was_skipped: bool = False
    skip_reason: str | None = None
    background_used: str | None = None
    error_message: str | None = None
    cancelled: bool = False
    compression_attempts: int = 0
    final_quality: int | None = None
    compression_method: int | None = None
    processing_time_seconds: float = 0.0

    @property
    def outcome_state(self) -> str:
        """Estado funcional claro para informes y consumidores de la GUI."""
        if self.status == "error":
            return "error"
        if self.status == "cancelled":
            return "cancelado"
        if self.status == "skipped":
            return "sin_ahorro" if self.skip_reason == "no_benefit" else "omitido"
        return "optimizado"


@dataclass
class BatchResult:
    """Resultado estructurado de un lote de procesamiento."""

    results: list[ImageResult]
    cancelled: bool = False
    completed_files: int = 0
    total_files: int = 0
    processed_variants: int = 0

    @property
    def errors(self) -> list[ImageResult]:
        return [r for r in self.results if r.status == "error"]

    @property
    def skipped(self) -> list[ImageResult]:
        return [r for r in self.results if r.status == "skipped"]

    @property
    def ok(self) -> list[ImageResult]:
        return [r for r in self.results if r.status == "ok"]

    @property
    def cancelled_variants(self) -> list[ImageResult]:
        return [r for r in self.results if r.status == "cancelled"]

    @property
    def success_count(self) -> int:
        return len(self.ok)

    @property
    def error_count(self) -> int:
        return len(self.errors)

    @property
    def skip_count(self) -> int:
        return len(self.skipped)

    @property
    def cancelled_count(self) -> int:
        return len(self.cancelled_variants)


class Processor:
    def __init__(self, engine_manager: EngineManager | None = None) -> None:
        self.engine_manager = engine_manager or EngineManager()
        self.logger = get_logger("processor")
        self._cancel_event: Event | None = None

    # ------------------------------------------------------------------ #
    # Cancelación
    # ------------------------------------------------------------------ #
    def set_cancel_event(self, cancel_event: Event | None) -> None:
        """Asigna un evento de cancelación compartido.

        Cuando el evento se activa, el procesador detiene el lote de forma
        cooperativa entre archivos y variantes.
        """
        self._cancel_event = cancel_event

    def _is_cancelled(self) -> bool:
        return self._cancel_event is not None and self._cancel_event.is_set()

    # ------------------------------------------------------------------ #
    # Procesamiento por lotes
    # ------------------------------------------------------------------ #
    def process_batch(
        self,
        input_paths: list[Path],
        output_dir: Path | str,
        profile: Profile,
        output_format: str = "webp",
        protections: dict | None = None,
        jpeg_options: dict | None = None,
        metadata_options: dict | None = None,
        progress_callback=None,
    ) -> BatchResult:
        """Procesa varias imágenes generando todas las variantes del perfil.

        Parámetros:
            input_paths: lista de rutas a las imágenes de entrada.
            output_dir: carpeta de salida.
            profile: perfil de optimización (dimensiones, calidad, método).
            output_format: formato de salida ("webp", "jpeg", "png").
            protections: dict con políticas de calidad.
            jpeg_options: opciones específicas para el motor JPEG.
            metadata_options: opciones de conservación de metadatos.
            progress_callback: función opcional llamada tras procesar cada
                imagen (recibe el ImageResult y el índice actual).

        Devuelve un BatchResult con todos los ImageResult y el estado de
        cancelación.
        """
        output_dir = Path(output_dir)
        protections = protections or {}
        jpeg_options = jpeg_options or {}
        metadata_options = metadata_options or {}

        all_results: list[ImageResult] = []
        completed_files = 0
        processed_variants = 0

        for index, input_path in enumerate(input_paths):
            if self._is_cancelled():
                break

            results = self.process(
                input_path,
                output_dir,
                profile,
                output_format=output_format,
                protections=protections,
                jpeg_options=jpeg_options,
                metadata_options=metadata_options,
            )
            all_results.extend(results)
            completed_files += 1
            processed_variants += len(results)

            if progress_callback:
                progress_callback(
                    {
                        "current_file": input_path,
                        "file_index": index,
                        "total_files": len(input_paths),
                        "completed_files": completed_files,
                        "results": results,
                        "cancelled": self._is_cancelled(),
                    }
                )

        return BatchResult(
            results=all_results,
            cancelled=self._is_cancelled(),
            completed_files=completed_files,
            total_files=len(input_paths),
            processed_variants=processed_variants,
        )

    def process(
        self,
        input_path,
        output_dir,
        profile: Profile,
        output_format: str = "webp",
        protections: dict | None = None,
        jpeg_options: dict | None = None,
        metadata_options: dict | None = None,
    ) -> list[ImageResult]:
        """Procesa una imagen de entrada generando todas las variantes del perfil.

        Parámetros:
            input_path: ruta a la imagen de entrada.
            output_dir: carpeta de salida.
            profile: perfil de optimización (dimensiones, calidad, método).
            output_format: formato de salida ("webp", "jpeg", "png").
            protections: dict con políticas de calidad.
            jpeg_options: opciones específicas para el motor JPEG.
            metadata_options: opciones de conservación de metadatos
                (preserve_icc, preserve_exif, remove_orientation_after_transpose).
        """
        input_path = Path(input_path)
        output_dir = Path(output_dir)
        results: list[ImageResult] = []
        protections = protections or {}
        jpeg_options = jpeg_options or {}
        metadata_options = metadata_options or {}

        # Obtener el motor para el formato de salida
        try:
            engine = self.engine_manager.get_engine(output_format)
        except ValueError as exc:
            results.append(
                self._error_result(
                    input_path, profile, str(exc), output_format=output_format
                )
            )
            return results

        # Cargar imagen de entrada
        try:
            image, metadata = load_image(input_path)
        except Exception as exc:  # noqa: BLE001 - se reporta y se continúa
            results.append(
                self._error_result(
                    input_path, profile, str(exc), output_format=output_format
                )
            )
            return results

        try:
            # --- Protección: imagen ya optimizada ---
            # Al pulsar "Optimizar" se debe producir un archivo de salida incluso
            # cuando la imagen ya tenga dimensiones/calidad similares al perfil.
            # Las omisiones por estas protecciones solo se aplican si el usuario o
            # la configuración las activan explícitamente.
            prefer_original = protections.get("prefer_original_if_heavier", False)
            skip_optimized = protections.get("skip_if_already_optimized", False)
            min_savings = protections.get("min_savings_percent", 0.0)

            # Extraer metadatos según configuración
            preserve_icc = metadata_options.get("preserve_icc", True)
            preserve_exif = metadata_options.get("preserve_exif", True)

            icc_profile = metadata.icc_profile if preserve_icc else None
            exif = metadata.exif if preserve_exif else None

            if skip_optimized and self._is_already_optimized(
                metadata, output_format, profile
            ):
                for variant in profile.variants():
                    if self._is_cancelled():
                        break
                    results.append(
                        self._skipped_result(
                            input_path,
                            profile,
                            variant,
                            output_format,
                            reason="already_optimized",
                        )
                    )
                return results

            # Procesar cada variante
            for variant in profile.variants():
                if self._is_cancelled():
                    break
                results.append(
                    self._process_variant(
                        image,
                        metadata,
                        input_path,
                        output_dir,
                        profile,
                        variant,
                        engine,
                        output_format,
                        prefer_original,
                        min_savings,
                        jpeg_options,
                        icc_profile,
                        exif,
                        metadata_options,
                    )
                )
            return results

        finally:
            # La imagen fuente se mantiene viva durante todas las variantes y
            # se libera determinísticamente incluso ante retornos o errores.
            image.close()
    # ------------------------------------------------------------------ #
    # Lógica interna por variante
    # ------------------------------------------------------------------ #
    def _process_variant(
        self,
        image: Image.Image,
        metadata,
        input_path: Path,
        output_dir: Path,
        profile: Profile,
        variant: Variant,
        engine: ImageEngine,
        output_format: str,
        prefer_original: bool,
        min_savings: float,
        jpeg_options: dict,
        icc_profile: bytes | None = None,
        exif: bytes | None = None,
        metadata_options: dict | None = None,
    ) -> ImageResult:
        started_at = perf_counter()
        compression_attempts = 0
        final_quality = variant.quality
        optimized: Image.Image | None = None
        try:
            optimized, final_width, final_height = engine.optimize(image, variant)
            output_path = OutputManager.get_output_path(
                input_path, output_dir, variant.suffix, output_format
            )

            # Si no se debe preservar ICC, eliminarlo de la imagen para evitar
            # que Pillow lo incruste desde image.info al guardar (especialmente
            # relevante para PNG).
            if icc_profile is None:
                optimized.info.pop("icc_profile", None)

            # Capturar color de fondo usado (para RGBA→JPEG)
            background_used = None
            if isinstance(engine, JPEngine):
                bg = jpeg_options.get("background_color", engine.background_color)
                background_used = str(bg)

            # Preparar metadatos para guardar
            save_kwargs = dict(jpeg_options)

            # ICC profile (ya filtrado por preserve_icc en process())
            if icc_profile is not None:
                save_kwargs["icc_profile"] = icc_profile

            # EXIF: aplicar orientación primero (ya hecho en optimize vía
            # exif_transpose), luego gestionar la etiqueta de orientación
            # según remove_orientation_after_transpose.
            remove_orientation = metadata_options.get(
                "remove_orientation_after_transpose", True
            )
            safe_exif = exif
            if exif is not None:
                try:
                    from PIL import Image as _Image

                    exif_obj = _Image.Exif()
                    exif_obj.load(exif)
                    if remove_orientation:
                        # Eliminar la etiqueta Orientation (274) ya aplicada
                        # por exif_transpose para evitar doble rotación.
                        if 274 in exif_obj:
                            del exif_obj[274]
                    else:
                        # Mantener información coherente: como los píxeles ya
                        # fueron transpuestos, establecer Orientation=1 (normal)
                        # para que no se aplique una rotación adicional.
                        exif_obj[274] = 1
                    safe_exif = exif_obj.tobytes()
                except Exception:
                    safe_exif = None

            if safe_exif is not None:
                save_kwargs["exif"] = safe_exif

            # Guardado adaptativo. Para WebP, las variantes se codifican en un
            # buffer con derrame automático a disco (8 MiB); solo la última
            # candidata se copia al destino definitivo. Así se evitan escrituras
            # repetidas del mismo archivo y se conserva exactamente la secuencia
            # de calidades y la condición de parada de la v11.
            if output_format.lower() == "webp":
                with SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b") as candidate:
                    engine.save(
                        optimized, candidate, variant.quality, variant.method, **save_kwargs
                    )
                    compression_attempts += 1
                    final_quality = variant.quality
                    candidate.seek(0, 2)
                    candidate_size = candidate.tell()

                    if candidate_size >= metadata.size_bytes:
                        for candidate_quality in range(variant.quality - 5, 54, -5):
                            if self._is_cancelled():
                                break
                            candidate.seek(0)
                            candidate.truncate(0)
                            engine.save(
                                optimized, candidate, candidate_quality, variant.method, **save_kwargs
                            )
                            compression_attempts += 1
                            final_quality = candidate_quality
                            candidate.seek(0, 2)
                            candidate_size = candidate.tell()
                            if candidate_size < metadata.size_bytes:
                                break

                    candidate.seek(0)
                    with output_path.open("wb") as destination:
                        copyfileobj(candidate, destination, length=1024 * 1024)
            else:
                engine.save(
                    optimized, output_path, variant.quality, variant.method, **save_kwargs
                )
                compression_attempts += 1
                final_quality = variant.quality

            validation_ok = engine.validate_output(
                output_path, final_width, final_height
            )

            if not validation_ok:
                if output_path.exists():
                    output_path.unlink()
                return self._error_result(
                    input_path,
                    profile,
                    "El archivo generado no pasó la validación",
                    variant=variant,
                    output_format=output_format,
                )

            final_size = output_path.stat().st_size
            savings = metadata.size_bytes - final_size
            percent = (
                (savings / metadata.size_bytes * 100.0)
                if metadata.size_bytes
                else 0.0
            )

            # --- Protección: resultado más pesado que el original ---
            # Para WebP, nunca se conserva una salida más pesada que el
            # original: la búsqueda adaptativa ya agotó su rango de calidad.
            protect_heavier = prefer_original or output_format.lower() == "webp"
            heavier_or_equal = (
                final_size >= metadata.size_bytes
                if output_format.lower() == "webp"
                else final_size > metadata.size_bytes
            )
            if protect_heavier and heavier_or_equal:
                output_path.unlink()
                skipped_result = self._skipped_result(
                    input_path,
                    profile,
                    variant,
                    output_format,
                    reason="no_benefit" if output_format.lower() == "webp" else "heavier_result",
                    original_width=metadata.width,
                    original_height=metadata.height,
                    original_size=metadata.size_bytes,
                )
                skipped_result.compression_attempts = compression_attempts
                skipped_result.final_quality = final_quality
                skipped_result.compression_method = variant.method
                skipped_result.processing_time_seconds = round(perf_counter() - started_at, 4)
                return skipped_result

            # --- Protección: umbral de ahorro mínimo ---
            # Un umbral de 0 significa "sin umbral": permite guardar el
            # resultado aunque el ahorro sea nulo o ligeramente negativo.
            # Solo un valor positivo exige un porcentaje mínimo de ahorro.
            if min_savings > 0 and percent < min_savings:
                output_path.unlink()
                return self._skipped_result(
                    input_path,
                    profile,
                    variant,
                    output_format,
                    reason="below_threshold",
                    original_width=metadata.width,
                    original_height=metadata.height,
                    original_size=metadata.size_bytes,
                )

            return ImageResult(
                input_path=input_path,
                output_path=output_path,
                filename=output_path.name,
                original_width=metadata.width,
                original_height=metadata.height,
                original_size=metadata.size_bytes,
                final_width=final_width,
                final_height=final_height,
                final_size=final_size,
                savings_bytes=savings,
                reduction_percent=percent,
                profile=profile.name,
                variant=variant.name,
                status="ok",
                validation_ok=True,
                output_format=output_format,
                background_used=background_used,
                compression_attempts=compression_attempts,
                final_quality=final_quality,
                compression_method=variant.method,
                processing_time_seconds=round(perf_counter() - started_at, 4),
            )
        except Exception as exc:  # noqa: BLE001 - se registra y se continúa
            self.logger.error(
                "Error procesando %s (variante %s): %s",
                input_path,
                variant.name,
                exc,
            )
            error_result = self._error_result(
                input_path,
                profile,
                str(exc),
                variant=variant,
                output_format=output_format,
            )
            error_result.compression_attempts = compression_attempts
            error_result.final_quality = final_quality if compression_attempts else None
            error_result.compression_method = variant.method
            error_result.processing_time_seconds = round(perf_counter() - started_at, 4)
            return error_result
        finally:
            # optimize() puede devolver la fuente original (sin conversiones
            # ni resize) o una imagen derivada. Solo cerramos esta última aquí.
            if optimized is not None and optimized is not image:
                try:
                    optimized.close()
                except Exception:  # noqa: BLE001
                    self.logger.debug("No se pudo cerrar la imagen derivada", exc_info=True)

    # ------------------------------------------------------------------ #
    # Protecciones y resultados auxiliares
    # ------------------------------------------------------------------ #
    @staticmethod
    def _is_already_optimized(
        metadata, output_format: str, profile: Profile
    ) -> bool:
        """Detecta si la imagen ya está en el formato de salida y sus
        dimensiones encajan dentro de los límites del perfil, por lo que no
        necesita reprocesamiento."""
        if metadata.format.upper() != output_format.upper():
            return False
        for variant in profile.variants():
            if variant.max_width and metadata.width > variant.max_width:
                return False
            if variant.max_height and metadata.height > variant.max_height:
                return False
        return True

    @staticmethod
    def _skipped_result(
        input_path: Path,
        profile: Profile,
        variant: Variant,
        output_format: str,
        reason: str,
        original_width: int = 0,
        original_height: int = 0,
        original_size: int = 0,
    ) -> ImageResult:
        if original_size == 0:
            original_size = (
                input_path.stat().st_size if input_path.exists() else 0
            )
        if original_width == 0 and original_height == 0:
            try:
                from PIL import Image as _Image

                with _Image.open(input_path) as im:
                    original_width = im.width
                    original_height = im.height
            except Exception:
                original_width = 0
                original_height = 0
        return ImageResult(
            input_path=input_path,
            output_path=None,
            filename=input_path.name,
            original_width=original_width,
            original_height=original_height,
            original_size=original_size,
            final_width=0,
            final_height=0,
            final_size=0,
            savings_bytes=0,
            reduction_percent=0.0,
            profile=profile.name,
            variant=variant.name,
            status="skipped",
            validation_ok=True,
            output_format=output_format,
            was_skipped=True,
            skip_reason=reason,
        )

    @staticmethod
    def _error_result(
        input_path: Path,
        profile: Profile,
        message: str,
        variant: Variant | None = None,
        output_format: str = "webp",
    ) -> ImageResult:
        variant_name = variant.name if variant else ""
        original_size = (
            input_path.stat().st_size if input_path.exists() else 0
        )
        return ImageResult(
            input_path=input_path,
            output_path=None,
            filename=input_path.name,
            original_width=0,
            original_height=0,
            original_size=original_size,
            final_width=0,
            final_height=0,
            final_size=0,
            savings_bytes=0,
            reduction_percent=0.0,
            profile=profile.name,
            variant=variant_name,
            status="error",
            validation_ok=False,
            output_format=output_format,
            error_message=message,
        )

    @staticmethod
    def _cancelled_result(
        input_path: Path,
        profile: Profile,
        variant: Variant | None,
        output_format: str,
    ) -> ImageResult:
        variant_name = variant.name if variant else ""
        original_size = (
            input_path.stat().st_size if input_path.exists() else 0
        )
        return ImageResult(
            input_path=input_path,
            output_path=None,
            filename=input_path.name,
            original_width=0,
            original_height=0,
            original_size=original_size,
            final_width=0,
            final_height=0,
            final_size=0,
            savings_bytes=0,
            reduction_percent=0.0,
            profile=profile.name,
            variant=variant_name,
            status="cancelled",
            validation_ok=False,
            output_format=output_format,
            cancelled=True,
        )
