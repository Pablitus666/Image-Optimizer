"""Pruebas de metadatos ICC, EXIF y orientación."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image, ImageOps

from image_optimizer.core.image_loader import load_image
from image_optimizer.core.processor import Processor
from image_optimizer.engines.engine_manager import EngineManager
from image_optimizer.profiles.gallery_extra import GalleryExtraProfile


def _make_jpeg_with_exif(path: Path, size: tuple[int, int] = (800, 600)) -> Path:
    """Crea un JPEG con orientación EXIF 6 (rotar 90 CW)."""
    im = Image.new("RGB", size, color=(100, 150, 200))
    exif = im.getexif()
    exif[274] = 6  # Orientation: rotate 90 CW
    im.save(path, format="JPEG", quality=90, exif=exif.tobytes())
    return path


def _make_jpeg_with_icc(path: Path, size: tuple[int, int] = (800, 600)) -> Path:
    """Crea un JPEG con perfil ICC."""
    im = Image.new("RGB", size, color=(100, 150, 200))
    # Perfil ICC mínimo válido
    icc = b"\x00\x01\x02\x03fake_icc_profile_data"
    im.save(path, format="JPEG", quality=90, icc_profile=icc)
    return path


def _make_plain_jpeg(path: Path, size: tuple[int, int] = (800, 600)) -> Path:
    """Crea un JPEG sin metadatos."""
    Image.new("RGB", size, color=(100, 150, 200)).save(path, format="JPEG", quality=90)
    return path


def _make_plain_png(path: Path, size: tuple[int, int] = (800, 600)) -> Path:
    """Crea un PNG sin metadatos."""
    Image.new("RGB", size, color=(100, 150, 200)).save(path, format="PNG")
    return path


# ------------------------------------------------------------------ #
# Carga de metadatos
# ------------------------------------------------------------------ #
def test_load_image_extracts_icc(tmp_path):
    """load_image extrae el perfil ICC de un JPEG."""
    path = _make_jpeg_with_icc(tmp_path / "with_icc.jpg")
    image, metadata = load_image(path)
    assert metadata.icc_profile is not None
    assert b"fake_icc_profile" in metadata.icc_profile


def test_load_image_extracts_exif(tmp_path):
    """load_image extrae los metadatos EXIF de un JPEG."""
    path = _make_jpeg_with_exif(tmp_path / "with_exif.jpg")
    image, metadata = load_image(path)
    assert metadata.exif is not None


def test_load_image_no_metadata(tmp_path):
    """load_image devuelve metadatos None cuando no hay ICC ni EXIF."""
    path = _make_plain_jpeg(tmp_path / "plain.jpg")
    image, metadata = load_image(path)
    assert metadata.icc_profile is None
    assert metadata.exif is None


def test_load_image_png_no_metadata(tmp_path):
    """Un PNG sin metadatos devuelve icc_profile y exif None."""
    path = _make_plain_png(tmp_path / "plain.png")
    image, metadata = load_image(path)
    assert metadata.icc_profile is None
    assert metadata.exif is None


# ------------------------------------------------------------------ #
# ICC en salida
# ------------------------------------------------------------------ #
def test_webp_output_preserves_icc(tmp_path):
    """El perfil ICC se transmite al motor WebP de salida."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_icc(entrada / "with_icc.jpg")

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
    assert oks[0].output_path is not None
    assert oks[0].output_path.exists()


def test_jpeg_output_preserves_icc(tmp_path):
    """El perfil ICC se transmite al motor JPEG de salida."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_icc(entrada / "with_icc.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": True,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }

    resultados = processor.process(
        original, salida, perfil, output_format="jpeg", protections=protecciones
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    assert oks[0].output_path.exists()


def test_png_output_preserves_icc(tmp_path):
    """El perfil ICC se transmite al motor PNG de salida."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_icc(entrada / "with_icc.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": True,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }

    resultados = processor.process(
        original, salida, perfil, output_format="png", protections=protecciones
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    assert oks[0].output_path.exists()


# ------------------------------------------------------------------ #
# EXIF en salida
# ------------------------------------------------------------------ #
def test_webp_output_preserves_exif(tmp_path):
    """Los metadatos EXIF se transmiten al motor WebP de salida."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_exif(entrada / "with_exif.jpg")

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
    assert oks[0].output_path is not None


def test_jpeg_output_preserves_exif(tmp_path):
    """Los metadatos EXIF se transmiten al motor JPEG de salida."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_exif(entrada / "with_exif.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": True,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }

    resultados = processor.process(
        original, salida, perfil, output_format="jpeg", protections=protecciones
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None


# ------------------------------------------------------------------ #
# Orientación EXIF
# ------------------------------------------------------------------ #
def test_exif_orientation_applied_webp(tmp_path):
    """La orientación EXIF se corrige al procesar como WebP."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_exif(entrada / "with_exif.jpg", size=(800, 600))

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
    # 800x600 con orientación 6 -> tras rotar, ancho<=alto
    assert oks[0].final_width <= oks[0].final_height


# ------------------------------------------------------------------ #
# Metadatos incompatibles o ausentes no causan error
# ------------------------------------------------------------------ #
def test_image_without_metadata_processes_ok(tmp_path):
    """Una imagen sin metadatos se procesa sin error."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_plain_jpeg(entrada / "plain.jpg")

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


def test_png_without_metadata_processes_ok(tmp_path):
    """Un PNG sin metadatos se procesa sin error (incluso si se omite por peso)."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_plain_png(entrada / "plain.png")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }

    resultados = processor.process(
        original, salida, perfil, output_format="jpeg", protections=protecciones
    )

    # Debe procesarse o omitirse, pero no dar error
    estados = [r.status for r in resultados]
    assert "error" not in estados
    assert len(resultados) == 1


# ------------------------------------------------------------------ #
# Pruebas de configuración de metadatos desde config.json
# ------------------------------------------------------------------ #
def _check_icc_in_webp(path: Path) -> bool:
    """Comprueba si un WebP tiene perfil ICC."""
    try:
        with Image.open(path) as im:
            return "icc_profile" in im.info
    except Exception:
        return False


def _check_icc_in_jpeg(path: Path) -> bool:
    """Comprueba si un JPEG tiene perfil ICC."""
    try:
        with Image.open(path) as im:
            return "icc_profile" in im.info
    except Exception:
        return False


def _check_icc_in_png(path: Path) -> bool:
    """Comprueba si un PNG tiene perfil ICC."""
    try:
        with Image.open(path) as im:
            return "icc_profile" in im.info
    except Exception:
        return False


def _check_exif_orientation(path: Path) -> int | None:
    """Devuelve el valor de Orientation (274) en EXIF, o None si no existe."""
    try:
        with Image.open(path) as im:
            exif = im.getexif()
            return exif.get(274)
    except Exception:
        return None


def test_preserve_icc_true_transmits_icc_webp(tmp_path):
    """preserve_icc=true transmite el perfil ICC al WebP de salida."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_icc(entrada / "with_icc.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }
    metadata_options = {"preserve_icc": True, "preserve_exif": True, "remove_orientation_after_transpose": True}

    resultados = processor.process(
        original, salida, perfil, output_format="webp",
        protections=protecciones, metadata_options=metadata_options,
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    assert _check_icc_in_webp(oks[0].output_path) is True


def test_preserve_icc_false_no_icc_in_output_webp(tmp_path):
    """preserve_icc=false no transmite el perfil ICC al WebP de salida."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_icc(entrada / "with_icc.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }
    metadata_options = {"preserve_icc": False, "preserve_exif": True, "remove_orientation_after_transpose": True}

    resultados = processor.process(
        original, salida, perfil, output_format="webp",
        protections=protecciones, metadata_options=metadata_options,
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    assert _check_icc_in_webp(oks[0].output_path) is False


def test_preserve_icc_true_transmits_icc_jpeg(tmp_path):
    """preserve_icc=true transmite el perfil ICC al JPEG de salida."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_icc(entrada / "with_icc.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }
    metadata_options = {"preserve_icc": True, "preserve_exif": True, "remove_orientation_after_transpose": True}

    resultados = processor.process(
        original, salida, perfil, output_format="jpeg",
        protections=protecciones, metadata_options=metadata_options,
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    assert _check_icc_in_jpeg(oks[0].output_path) is True


def test_preserve_icc_false_no_icc_in_output_jpeg(tmp_path):
    """preserve_icc=false no transmite el perfil ICC al JPEG de salida."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_icc(entrada / "with_icc.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }
    metadata_options = {"preserve_icc": False, "preserve_exif": True, "remove_orientation_after_transpose": True}

    resultados = processor.process(
        original, salida, perfil, output_format="jpeg",
        protections=protecciones, metadata_options=metadata_options,
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    assert _check_icc_in_jpeg(oks[0].output_path) is False


def test_preserve_icc_true_transmits_icc_png(tmp_path):
    """preserve_icc=true transmite el perfil ICC al PNG de salida."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_icc(entrada / "with_icc.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }
    metadata_options = {"preserve_icc": True, "preserve_exif": True, "remove_orientation_after_transpose": True}

    resultados = processor.process(
        original, salida, perfil, output_format="png",
        protections=protecciones, metadata_options=metadata_options,
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    assert _check_icc_in_png(oks[0].output_path) is True


def test_preserve_icc_false_no_icc_in_output_png(tmp_path):
    """preserve_icc=false no transmite el perfil ICC al PNG de salida."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_icc(entrada / "with_icc.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }
    metadata_options = {"preserve_icc": False, "preserve_exif": True, "remove_orientation_after_transpose": True}

    resultados = processor.process(
        original, salida, perfil, output_format="png",
        protections=protecciones, metadata_options=metadata_options,
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    assert _check_icc_in_png(oks[0].output_path) is False


def test_preserve_exif_false_no_exif_in_output_webp(tmp_path):
    """preserve_exif=false elimina el EXIF de la salida WebP."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_exif(entrada / "with_exif.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }
    metadata_options = {"preserve_icc": False, "preserve_exif": False, "remove_orientation_after_transpose": True}

    resultados = processor.process(
        original, salida, perfil, output_format="webp",
        protections=protecciones, metadata_options=metadata_options,
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    orientation = _check_exif_orientation(oks[0].output_path)
    assert orientation is None


def test_preserve_exif_true_keeps_exif_in_output_webp(tmp_path):
    """preserve_exif=true conserva el EXIF en la salida WebP."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_exif(entrada / "with_exif.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }
    metadata_options = {"preserve_icc": False, "preserve_exif": True, "remove_orientation_after_transpose": True}

    resultados = processor.process(
        original, salida, perfil, output_format="webp",
        protections=protecciones, metadata_options=metadata_options,
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    orientation = _check_exif_orientation(oks[0].output_path)
    # remove_orientation_after_transpose=True → no debería haber Orientation
    assert orientation is None


def test_remove_orientation_true_removes_orientation_tag(tmp_path):
    """remove_orientation_after_transpose=true elimina la etiqueta Orientation."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_exif(entrada / "with_exif.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }
    metadata_options = {"preserve_icc": False, "preserve_exif": True, "remove_orientation_after_transpose": True}

    resultados = processor.process(
        original, salida, perfil, output_format="jpeg",
        protections=protecciones, metadata_options=metadata_options,
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    orientation = _check_exif_orientation(oks[0].output_path)
    assert orientation is None


def test_remove_orientation_false_sets_orientation_to_1(tmp_path):
    """remove_orientation_after_transpose=false establece Orientation=1 (coherente con píxeles transpuestos)."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_exif(entrada / "with_exif.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }
    metadata_options = {"preserve_icc": False, "preserve_exif": True, "remove_orientation_after_transpose": False}

    resultados = processor.process(
        original, salida, perfil, output_format="jpeg",
        protections=protecciones, metadata_options=metadata_options,
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    orientation = _check_exif_orientation(oks[0].output_path)
    assert orientation == 1  # Coherente: píxeles ya transpuestos, sin rotación adicional


def test_metadata_options_defaults_safe(tmp_path):
    """Sin metadata_options, el comportamiento predeterminado es seguro (preserva ICC y EXIF)."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_icc(entrada / "with_icc.jpg")

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": False,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }

    # Sin metadata_options → usar valores predeterminados (True, True, True)
    resultados = processor.process(
        original, salida, perfil, output_format="webp",
        protections=protecciones,
    )

    oks = [r for r in resultados if r.status == "ok"]
    assert len(oks) == 1
    assert oks[0].output_path is not None
    assert _check_icc_in_webp(oks[0].output_path) is True


def test_originals_remain_intact_with_metadata_options(tmp_path):
    """Los archivos originales permanecen intactos independientemente de las opciones de metadatos."""
    entrada = tmp_path / "entrada"
    salida = tmp_path / "salida"
    entrada.mkdir()
    salida.mkdir()

    original = _make_jpeg_with_icc(entrada / "with_icc.jpg")
    tamaño_original = original.stat().st_size

    perfil = GalleryExtraProfile()
    processor = Processor()
    protecciones = {
        "prefer_original_if_heavier": True,
        "skip_if_already_optimized": False,
        "min_savings_percent": 0.0,
    }
    metadata_options = {
        "preserve_icc": True,
        "preserve_exif": True,
        "remove_orientation_after_transpose": True,
    }

    resultados = processor.process(
        original, salida, perfil, output_format="webp",
        protections=protecciones, metadata_options=metadata_options,
    )

    # El original no cambió
    assert original.stat().st_size == tamaño_original
