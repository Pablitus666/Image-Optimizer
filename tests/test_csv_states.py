"""Pruebas de estados en el CSV: ok, skipped, fallo."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from image_optimizer.core.processor import ImageResult, Processor
from image_optimizer.engines.engine_manager import EngineManager
from image_optimizer.profiles.gallery_extra import GalleryExtraProfile
from image_optimizer.reports.report_generator import generate_csv


def _make_jpeg(path: Path, size: tuple[int, int] = (800, 600)) -> Path:
    Image.new("RGB", size, color=(100, 150, 200)).save(path, format="JPEG", quality=90)
    return path


def _make_small_png(path: Path, size: tuple[int, int] = (1, 1)) -> Path:
    Image.new("RGB", size, color=(10, 20, 30)).save(path, format="PNG", optimize=True)
    return path


# ------------------------------------------------------------------ #
# Estados en CSV
# ------------------------------------------------------------------ #
def test_csv_estado_ok_para_procesados_correctamente(tmp_path):
    """Los resultados exitosos muestran estado=ok y estado_validacion=ok."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg(entrada / "foto.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": True,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }

    resultados = processor.process(
        original, salida, perfil, output_format="webp", protections=protecciones
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1

    csv_path = tmp_path / "reporte.csv"
    generate_csv(oks, csv_path)

    contenido = csv_path.read_text(encoding="utf-8")
    assert "ok,ok," in contenido  # estado_validacion=ok, estado=ok


def test_csv_estado_skipped_no_es_fallo(tmp_path):
    """Un resultado omitido no muestra estado_validacion=fallo."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_small_png(entrada / "tiny.png")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": True,
        "skip_if_already_optimized": False,
        "min_savings_percent": 50.0,  # Forzar below_threshold
    }

    resultados = processor.process(
        original, salida, perfil, output_format="webp", protections=protecciones
    )

    skips = [r for r in resultados if r.status == "skipped"]
    assert len(skips) >= 1

    csv_path = tmp_path / "reporte.csv"
    generate_csv(skips, csv_path)

    contenido = csv_path.read_text(encoding="utf-8")
    # estado_validacion debe ser "ok" (no es fallo), estado debe ser "skipped"
    assert "ok,skipped," in contenido
    assert "fallo,skipped," not in contenido


def test_csv_estado_fallo_para_errores(tmp_path):
    """Los resultados con error muestran estado_validacion=fallo."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    # Archivo corrupto con extensión de imagen
    corrupto = entrada / "corrupto.jpg"
    corrupto.write_bytes(b"esto no es una imagen")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": True,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }

    resultados = processor.process(
        corrupto, salida, perfil, output_format="webp", protections=protecciones
    )

    errores = [r for r in resultados if r.status == "error"]
    assert len(errores) == 1

    csv_path = tmp_path / "reporte.csv"
    generate_csv(errores, csv_path)

    contenido = csv_path.read_text(encoding="utf-8")
    assert "fallo,error," in contenido


def test_csv_incluye_motivo_omitido(tmp_path):
    """El CSV incluye la columna motivo_omitido con el motivo concreto."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_small_png(entrada / "tiny.png")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": True,
        "skip_if_already_optimized": False,
        "min_savings_percent": 50.0,
    }

    resultados = processor.process(
        original, salida, perfil, output_format="webp", protections=protecciones
    )

    skips = [r for r in resultados if r.status == "skipped"]
    assert len(skips) >= 1

    csv_path = tmp_path / "reporte.csv"
    generate_csv(skips, csv_path)

    contenido = csv_path.read_text(encoding="utf-8")
    # El motivo debe aparecer en la columna motivo_omitido
    assert "below_threshold" in contenido or "heavier_result" in contenido


def test_csv_ya_optimizado_motivo(tmp_path):
    """Una imagen ya optimizada muestra motivo_omitido=already_optimized."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    # WebP pequeño que encaja en gallery-extra
    Image.new("RGB", (800, 600), color=(100, 150, 200)).save(
        entrada / "ya_opt.webp", format="WEBP", quality=80
    )

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": True,
        "skip_if_already_optimized": True,
        "min_savings_percent": 0.0,
    }

    resultados = processor.process(
        entrada / "ya_opt.webp", salida, perfil, output_format="webp", protections=protecciones
    )

    skips = [r for r in resultados if r.status == "skipped"]
    assert len(skips) == 1
    assert skips[0].skip_reason == "already_optimized"

    csv_path = tmp_path / "reporte.csv"
    generate_csv(skips, csv_path)

    contenido = csv_path.read_text(encoding="utf-8")
    assert "already_optimized" in contenido


def test_csv_heavier_result_motivo(tmp_path):
    """Un resultado más pesado muestra motivo_omitido=heavier_result."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg(entrada / "foto.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": True,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }

    resultados = processor.process(
        original, salida, perfil, output_format="webp", protections=protecciones
    )

    # Puede ser ok o skipped (heavier_result) dependiendo del tamaño real
    skips = [r for r in resultados if r.status == "skipped"]
    if skips:
        csv_path = tmp_path / "reporte.csv"
        generate_csv(skips, csv_path)
        contenido = csv_path.read_text(encoding="utf-8")
        assert "heavier_result" in contenido


# ------------------------------------------------------------------ #
# Estado validation_ok distinguido de estado
# ------------------------------------------------------------------ #
def test_validation_ok_true_for_skipped(tmp_path):
    """validation_ok=True para resultados skipped (no es un fallo de validación)."""
    from image_optimizer.core.processor import ImageResult

    r = ImageResult(
        input_path=Path("/tmp/test.jpg"),
        output_path=None,
        filename="test.jpg",
        original_width=800,
        original_height=600,
        original_size=10000,
        final_width=0,
        final_height=0,
        final_size=0,
        savings_bytes=0,
        reduction_percent=0.0,
        profile="gallery-extra",
        variant="extra",
        status="skipped",
        validation_ok=True,
        output_format="webp",
        was_skipped=True,
        skip_reason="already_optimized",
    )
    assert r.status == "skipped"
    assert r.validation_ok is True
    assert r.was_skipped is True


def test_validation_ok_false_for_error(tmp_path):
    """validation_ok=False para resultados con error."""
    from image_optimizer.core.processor import ImageResult

    r = ImageResult(
        input_path=Path("/tmp/test.jpg"),
        output_path=None,
        filename="test.jpg",
        original_width=0,
        original_height=0,
        original_size=1000,
        final_width=0,
        final_height=0,
        final_size=0,
        savings_bytes=0,
        reduction_percent=0.0,
        profile="gallery-extra",
        variant="extra",
        status="error",
        validation_ok=False,
        output_format="webp",
        error_message="archivo corrupto",
    )
    assert r.status == "error"
    assert r.validation_ok is False
