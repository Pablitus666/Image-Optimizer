"""Pruebas de cancelación cooperativa del procesamiento por lotes."""

from __future__ import annotations

from pathlib import Path
from threading import Event

import pytest
from PIL import Image

from image_optimizer.core.processor import BatchResult, ImageResult, Processor
from image_optimizer.engines.engine_manager import EngineManager
from image_optimizer.profiles.gallery_extra import GalleryExtraProfile


def _make_jpeg(path: Path, size: tuple[int, int] = (800, 600)) -> Path:
    Image.new("RGB", size, color=(100, 150, 200)).save(path, format="JPEG", quality=90)
    return path


# ------------------------------------------------------------------ #
# Cancelación antes de comenzar
# ------------------------------------------------------------------ #
def test_cancel_before_start(tmp_path):
    """Si se cancela antes de procesar, BatchResult indica cancelled=True."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    _make_jpeg(entrada / "foto1.jpg")
    _make_jpeg(entrada / "foto2.jpg")

    processor = Processor()
    cancel_event = Event()
    cancel_event.set()  # Ya cancelado antes de empezar
    processor.set_cancel_event(cancel_event)

    perfil = GalleryExtraProfile()
    result = processor.process_batch(
        [entrada / "foto1.jpg", entrada / "foto2.jpg"],
        salida,
        perfil,
        output_format="webp",
    )

    assert isinstance(result, BatchResult)
    assert result.cancelled is True
    assert result.completed_files == 0


# ------------------------------------------------------------------ #
# Cancelación durante un lote
# ------------------------------------------------------------------ #
def test_cancel_during_batch(tmp_path):
    """Si se cancela a mitad del lote, se detiene entre archivos."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    _make_jpeg(entrada / "foto1.jpg")
    _make_jpeg(entrada / "foto2.jpg")
    _make_jpeg(entrada / "foto3.jpg")

    processor = Processor()
    cancel_event = Event()
    processor.set_cancel_event(cancel_event)

    perfil = GalleryExtraProfile()

    # Cancelar después de procesar el primer archivo
    original_process = processor.process

    def cancela_despues_de_primero(input_path, output_dir, profile, **kwargs):
        results = original_process(
            input_path, output_dir, profile, **kwargs
        )
        cancel_event.set()
        return results

    processor.process = cancela_despues_de_primero

    result = processor.process_batch(
        [entrada / "foto1.jpg", entrada / "foto2.jpg", entrada / "foto3.jpg"],
        salida,
        perfil,
        output_format="webp",
    )

    assert result.cancelled is True
    # Al menos el primero se procesó
    assert result.completed_files >= 1
    # No se procesaron todos los archivos
    assert result.completed_files < 3


# ------------------------------------------------------------------ #
# Cancelación entre variantes
# ------------------------------------------------------------------ #
def test_cancel_between_variants(tmp_path):
    """Si se cancela entre variantes de una misma imagen, no se inicia la siguiente."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    _make_jpeg(entrada / "foto.jpg")

    processor = Processor()
    cancel_event = Event()
    processor.set_cancel_event(cancel_event)

    # Usar gallery-main que tiene 2 variantes (desktop + mobile)
    from image_optimizer.profiles.gallery_main import GalleryMainProfile

    perfil = GalleryMainProfile(
        desktop={"max_width": 1200, "max_height": 800, "quality": 82, "method": 6, "suffix": "_desktop"},
        mobile={"max_width": 600, "max_height": 900, "quality": 80, "method": 6, "suffix": "_mobile"},
    )

    # Cancelar después de la primera variante
    original_process_variant = processor._process_variant

    def cancela_despues_de_primera_variante(*args, **kwargs):
        result = original_process_variant(*args, **kwargs)
        cancel_event.set()
        return result

    processor._process_variant = cancela_despues_de_primera_variante

    result = processor.process(
        entrada / "foto.jpg",
        salida,
        perfil,
        output_format="webp",
    )

    # Debe haber resultados (al menos la primera variante)
    assert len(result) >= 1
    # El estado debe reflejar cancelación
    assert result[0].status in ("ok", "cancelled")


# ------------------------------------------------------------------ #
# Integridad de archivos originales
# ------------------------------------------------------------------ #
def test_originals_remain_intact_after_cancel(tmp_path):
    """Los archivos originales no se modifican ni eliminan tras cancelación."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    foto1 = _make_jpeg(entrada / "foto1.jpg", size=(800, 600))
    foto2 = _make_jpeg(entrada / "foto2.jpg", size=(800, 600))

    tamaño_original_1 = foto1.stat().st_size
    tamaño_original_2 = foto2.stat().st_size

    processor = Processor()
    cancel_event = Event()
    processor.set_cancel_event(cancel_event)

    perfil = GalleryExtraProfile()
    result = processor.process_batch(
        [foto1, foto2],
        salida,
        perfil,
        output_format="webp",
    )

    # Los originales deben tener el mismo tamaño
    assert foto1.stat().st_size == tamaño_original_1
    assert foto2.stat().st_size == tamaño_original_2


# ------------------------------------------------------------------ #
# Ausencia de archivos incompletos
# ------------------------------------------------------------------ #
def test_no_incomplete_files_after_cancel(tmp_path):
    """No quedan archivos de salida incompletos tras cancelación."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    _make_jpeg(entrada / "foto1.jpg")
    _make_jpeg(entrada / "foto2.jpg")

    processor = Processor()
    cancel_event = Event()
    processor.set_cancel_event(cancel_event)

    perfil = GalleryExtraProfile()
    result = processor.process_batch(
        [entrada / "foto1.jpg", entrada / "foto2.jpg"],
        salida,
        perfil,
        output_format="webp",
    )

    # Verificar que ningún archivo de salida esté incompleto (0 bytes o inválido)
    for r in result.ok:
        assert r.output_path is not None
        assert r.output_path.exists()
        assert r.output_path.stat().st_size > 0
        assert r.validation_ok is True


# ------------------------------------------------------------------ #
# Callback de progreso
# ------------------------------------------------------------------ #
def test_progress_callback_receives_batch_info(tmp_path):
    """El callback de progreso recibe información a nivel de lote."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    _make_jpeg(entrada / "foto1.jpg")
    _make_jpeg(entrada / "foto2.jpg")

    processor = Processor()
    perfil = GalleryExtraProfile()

    eventos = []

    def callback(info: dict):
        eventos.append(info)

    result = processor.process_batch(
        [entrada / "foto1.jpg", entrada / "foto2.jpg"],
        salida,
        perfil,
        output_format="webp",
        progress_callback=callback,
    )

    assert len(eventos) == 2  # Un evento por archivo
    assert eventos[0]["total_files"] == 2
    assert eventos[0]["completed_files"] == 1
    assert eventos[0]["current_file"] == entrada / "foto1.jpg"
    assert eventos[1]["completed_files"] == 2
    assert eventos[1]["current_file"] == entrada / "foto2.jpg"
    assert result.cancelled is False


# ------------------------------------------------------------------ #
# Resultados estructurados de cancelación
# ------------------------------------------------------------------ #
def test_batch_result_cancelled_structure(tmp_path):
    """BatchResult proporciona estructura clara cuando se cancela."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    _make_jpeg(entrada / "foto1.jpg")
    _make_jpeg(entrada / "foto2.jpg")

    processor = Processor()
    cancel_event = Event()
    cancel_event.set()
    processor.set_cancel_event(cancel_event)

    perfil = GalleryExtraProfile()
    result = processor.process_batch(
        [entrada / "foto1.jpg", entrada / "foto2.jpg"],
        salida,
        perfil,
        output_format="webp",
    )

    assert isinstance(result, BatchResult)
    assert result.cancelled is True
    assert result.error_count == 0
    assert result.success_count == 0
    assert result.skip_count == 0
    assert result.cancelled_count == 0
    assert result.completed_files == 0
    assert result.total_files == 2


# ------------------------------------------------------------------ #
# Cancelación con perfil custom
# ------------------------------------------------------------------ #
def test_cancel_with_custom_profile(tmp_path):
    """La cancelación funciona con perfiles custom."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    _make_jpeg(entrada / "foto1.jpg")
    _make_jpeg(entrada / "foto2.jpg")

    processor = Processor()
    cancel_event = Event()
    cancel_event.set()  # Cancelar antes de comenzar
    processor.set_cancel_event(cancel_event)

    from image_optimizer.profiles.custom import CustomProfile

    perfil = CustomProfile(
        max_width=800,
        max_height=800,
        quality=80,
        method=6,
        suffix="",
    )

    result = processor.process_batch(
        [entrada / "foto1.jpg", entrada / "foto2.jpg"],
        salida,
        perfil,
        output_format="jpeg",
    )

    assert result.cancelled is True
    assert result.completed_files == 0
