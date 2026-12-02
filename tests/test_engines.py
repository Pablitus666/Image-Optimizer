"""Pruebas de los motores de salida (WebP, JPEG, PNG) y el gestor de motores."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from image_optimizer.engines.base import ImageEngine
from image_optimizer.engines.engine_manager import EngineManager
from image_optimizer.engines.jpeg_engine import JPEngine
from image_optimizer.engines.png_engine import PngEngine
from image_optimizer.engines.webp_engine import WebPEngine
from image_optimizer.profiles.profile import Variant


def _make_image(path: Path, size: tuple[int, int] = (800, 600), mode: str = "RGB") -> Path:
    Image.new(mode, size, color=(100, 150, 200)).save(path, format="PNG")
    return path


# ------------------------------------------------------------------ #
# EngineManager
# ------------------------------------------------------------------ #
def test_engine_manager_list_formats():
    """El gestor lista los formatos disponibles."""
    mgr = EngineManager()
    formats = mgr.list_formats()
    assert "webp" in formats
    assert "jpeg" in formats
    assert "jpg" in formats
    assert "png" in formats


def test_engine_manager_get_webp():
    """Obtener el motor WebP."""
    mgr = EngineManager()
    engine = mgr.get_engine("webp")
    assert isinstance(engine, WebPEngine)
    assert engine.get_format_name() == "webp"
    assert engine.get_output_extension() == ".webp"


def test_engine_manager_get_jpeg():
    """Obtener el motor JPEG."""
    mgr = EngineManager()
    engine = mgr.get_engine("jpeg")
    assert isinstance(engine, JPEngine)
    assert engine.get_format_name() == "jpeg"
    assert engine.get_output_extension() == ".jpg"


def test_engine_manager_get_png():
    """Obtener el motor PNG."""
    mgr = EngineManager()
    engine = mgr.get_engine("png")
    assert isinstance(engine, PngEngine)
    assert engine.get_format_name() == "png"
    assert engine.get_output_extension() == ".png"


def test_engine_manager_get_jpg_alias():
    """'jpg' es un alias de 'jpeg'."""
    mgr = EngineManager()
    engine_jpg = mgr.get_engine("jpg")
    engine_jpeg = mgr.get_engine("jpeg")
    assert type(engine_jpg) is type(engine_jpeg)


def test_engine_manager_unknown_format():
    """Formato desconocido lanza ValueError."""
    mgr = EngineManager()
    try:
        mgr.get_engine("bmp")
    except ValueError as exc:
        assert "bmp" in str(exc).lower()
        assert "webp" in str(exc).lower()
    else:
        raise AssertionError("Se esperaba ValueError para formato desconocido")


def test_engine_manager_register_avif():
    """Se puede registrar un nuevo motor (ej. AVIF) sin modificar la clase."""
    mgr = EngineManager()

    class AvifEngine(ImageEngine):
        FORMAT_NAME = "avif"
        OUTPUT_EXTENSION = ".avif"

        def _prepare_mode(self, image):
            return image.convert("RGB")

        def save(self, image, output_path, quality, method, **kwargs):
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            image.save(output_path, format="AVIF", quality=quality)

        def validate_output(self, path, expected_width=None, expected_height=None):
            return True

    mgr.register_engine("avif", AvifEngine)
    engine = mgr.get_engine("avif")
    assert isinstance(engine, AvifEngine)
    assert engine.get_output_extension() == ".avif"
    assert "avif" in mgr.list_formats()


def test_avif_engine_roundtrip_when_available(tmp_path):
    """AVIF se codifica y valida cuando Pillow incluye el códec."""
    from PIL import features
    if not features.check("avif"):
        pytest.skip("Pillow no incluye soporte AVIF en este entorno")
    mgr = EngineManager()
    engine = mgr.get_engine("avif")
    image = Image.new("RGBA", (80, 60), (20, 100, 180, 180))
    output = tmp_path / "sample.avif"
    engine.save(image, output, 60, 6)
    assert engine.validate_output(output, 80, 60)
    with Image.open(output) as result:
        assert result.format == "AVIF"
        assert result.size == (80, 60)


# ------------------------------------------------------------------ #
# WebP engine
# ------------------------------------------------------------------ #
def test_webp_conversion_lossy(tmp_path):
    """Una imagen RGB se guarda como WebP con compresión con pérdida."""
    engine = WebPEngine()
    im = Image.new("RGB", (100, 100), color=(10, 20, 30))
    variant = Variant(name="t", max_width=None, max_height=None, quality=80, method=6)
    optimized, w, h = engine.optimize(im, variant)
    out = tmp_path / "salida.webp"
    engine.save(optimized, out, quality=80, method=6)

    assert out.exists()
    with Image.open(out) as im2:
        im2.load()
        assert im2.format == "WEBP"
        assert im2.size == (100, 100)


def test_webp_conversion_lossless(tmp_path):
    """WebP soporta modo sin pérdida."""
    engine = WebPEngine()
    im = Image.new("RGB", (100, 100), color=(10, 20, 30))
    variant = Variant(name="t", max_width=None, max_height=None, quality=80, method=6)
    optimized, _, _ = engine.optimize(im, variant)
    out = tmp_path / "salida_lossless.webp"
    engine.save(optimized, out, quality=80, method=6, lossless=True)

    assert out.exists()
    with Image.open(out) as im2:
        im2.load()
        assert im2.format == "WEBP"


def test_webp_transparency(tmp_path):
    """WebP conserva transparencia RGBA."""
    engine = WebPEngine()
    im = Image.new("RGBA", (100, 100), color=(255, 0, 0, 128))
    variant = Variant(name="t", max_width=None, max_height=None, quality=80, method=6)
    optimized, _, _ = engine.optimize(im, variant)
    out = tmp_path / "salida_rgba.webp"
    engine.save(optimized, out, quality=80, method=6)

    assert out.exists()
    with Image.open(out) as im2:
        im2.load()
        assert im2.format == "WEBP"
        assert im2.mode == "RGBA"


# ------------------------------------------------------------------ #
# JPEG engine
# ------------------------------------------------------------------ #
def test_jpeg_conversion_rgb(tmp_path):
    """Una imagen RGB se guarda como JPEG válida."""
    engine = JPEngine()
    im = Image.new("RGB", (100, 100), color=(10, 20, 30))
    variant = Variant(name="t", max_width=None, max_height=None, quality=85, method=6)
    optimized, w, h = engine.optimize(im, variant)
    out = tmp_path / "salida.jpg"
    engine.save(optimized, out, quality=85, method=6)

    assert out.exists()
    with Image.open(out) as im2:
        im2.load()
        assert im2.format == "JPEG"
        assert im2.size == (100, 100)
        assert im2.mode == "RGB"


def test_jpeg_rgba_to_background(tmp_path):
    """Una imagen RGBA se convierte a RGB sobre un fondo configurado (no se descarta alfa)."""
    engine = JPEngine(background_color=(0, 0, 0))  # fondo negro
    im = Image.new("RGBA", (100, 100), color=(255, 0, 0, 128))  # rojo semitransparente
    variant = Variant(name="t", max_width=None, max_height=None, quality=85, method=6)
    optimized, _, _ = engine.optimize(im, variant)
    out = tmp_path / "salida_rgba.jpg"
    engine.save(optimized, out, quality=85, method=6)

    assert out.exists()
    with Image.open(out) as im2:
        im2.load()
        assert im2.format == "JPEG"
        assert im2.mode == "RGB"


def test_jpeg_progressive(tmp_path):
    """JPEG soporta modo progresivo."""
    engine = JPEngine(progressive=True)
    im = Image.new("RGB", (100, 100), color=(10, 20, 30))
    variant = Variant(name="t", max_width=None, max_height=None, quality=85, method=6)
    optimized, _, _ = engine.optimize(im, variant)
    out = tmp_path / "salida_progressive.jpg"
    engine.save(optimized, out, quality=85, method=6, progressive=True)

    assert out.exists()
    with Image.open(out) as im2:
        im2.load()
        assert im2.format == "JPEG"


# ------------------------------------------------------------------ #
# PNG engine
# ------------------------------------------------------------------ #
def test_png_conversion_rgb(tmp_path):
    """Una imagen RGB se guarda como PNG válida."""
    engine = PngEngine()
    im = Image.new("RGB", (100, 100), color=(10, 20, 30))
    variant = Variant(name="t", max_width=None, max_height=None, quality=80, method=6)
    optimized, w, h = engine.optimize(im, variant)
    out = tmp_path / "salida.png"
    engine.save(optimized, out, quality=80, method=6)

    assert out.exists()
    with Image.open(out) as im2:
        im2.load()
        assert im2.format == "PNG"
        assert im2.size == (100, 100)


def test_png_transparency(tmp_path):
    """PNG conserva transparencia RGBA."""
    engine = PngEngine()
    im = Image.new("RGBA", (100, 100), color=(255, 0, 0, 128))
    variant = Variant(name="t", max_width=None, max_height=None, quality=80, method=6)
    optimized, _, _ = engine.optimize(im, variant)
    out = tmp_path / "salida_rgba.png"
    engine.save(optimized, out, quality=80, method=6)

    assert out.exists()
    with Image.open(out) as im2:
        im2.load()
        assert im2.format == "PNG"
        assert im2.mode == "RGBA"


def test_png_palette(tmp_path):
    """PNG conserva imágenes paletizadas."""
    engine = PngEngine()
    im = Image.new("P", (100, 100), color=1)
    variant = Variant(name="t", max_width=None, max_height=None, quality=80, method=6)
    optimized, _, _ = engine.optimize(im, variant)
    out = tmp_path / "salida_palette.png"
    engine.save(optimized, out, quality=80, method=6)

    assert out.exists()
    with Image.open(out) as im2:
        im2.load()
        assert im2.format == "PNG"


# ------------------------------------------------------------------ #
# Procesamiento por motor (redimensionamiento, EXIF)
# ------------------------------------------------------------------ #
def test_webp_resize_proportional(tmp_path):
    """El motor WebP redimensiona proporcionalmente."""
    engine = WebPEngine()
    im = Image.new("RGB", (2400, 1200), color=(50, 60, 70))
    variant = Variant(name="t", max_width=1200, max_height=None, quality=80, method=6)
    optimized, w, h = engine.optimize(im, variant)
    assert w == 1200
    assert h == 600


def test_webp_no_upscale(tmp_path):
    """El motor WebP no amplía imágenes pequeñas."""
    engine = WebPEngine()
    im = Image.new("RGB", (200, 150), color=(5, 6, 7))
    variant = Variant(name="t", max_width=1200, max_height=1200, quality=80, method=6)
    optimized, w, h = engine.optimize(im, variant)
    assert w == 200
    assert h == 150


def test_webp_exif_orientation(tmp_path):
    """El motor WebP corrige la orientación EXIF."""
    engine = WebPEngine()
    im = Image.new("RGB", (800, 600), color=(255, 0, 0))
    exif = im.getexif()
    exif[274] = 6  # rotate 90 CW
    variant = Variant(name="t", max_width=None, max_height=None, quality=80, method=6)
    optimized, w, h = engine.optimize(im, variant)
    assert w == 600
    assert h == 800


# ------------------------------------------------------------------ #
# Validación de salida por motor
# ------------------------------------------------------------------ #
def test_webp_validate_valid(tmp_path):
    """validate_output acepta un WebP válido."""
    engine = WebPEngine()
    im = Image.new("RGB", (100, 100), color=(10, 20, 30))
    out = tmp_path / "valid.webp"
    im.save(out, format="WEBP")
    assert engine.validate_output(out) is True


def test_webp_validate_invalid_format(tmp_path):
    """validate_output rechaza un archivo que no es WebP."""
    engine = WebPEngine()
    out = tmp_path / "not_webp.webp"
    out.write_bytes(b"not a webp file")
    assert engine.validate_output(out) is False


def test_jpeg_validate_valid(tmp_path):
    """validate_output acepta un JPEG válido."""
    engine = JPEngine()
    im = Image.new("RGB", (100, 100), color=(10, 20, 30))
    out = tmp_path / "valid.jpg"
    im.save(out, format="JPEG")
    assert engine.validate_output(out) is True


def test_png_validate_valid(tmp_path):
    """validate_output acepta un PNG válido."""
    engine = PngEngine()
    im = Image.new("RGB", (100, 100), color=(10, 20, 30))
    out = tmp_path / "valid.png"
    im.save(out, format="PNG")
    assert engine.validate_output(out) is True
