"""Pruebas del motor de optimización (PillowEngine)."""

from __future__ import annotations

from PIL import Image

from image_optimizer.engines.pillow_engine import PillowEngine
from image_optimizer.profiles.profile import Variant


def test_conversion_a_webp(engine, tmp_path):
    """Una imagen RGB se guarda como WebP válida."""
    image = Image.new("RGB", (100, 100), color=(10, 20, 30))
    out = tmp_path / "salida.webp"
    engine.save(image, out, quality=80, method=6)

    assert out.exists()
    with Image.open(out) as im:
        im.load()
        assert im.format == "WEBP"
        assert im.size == (100, 100)


def test_redimensionamiento_proporcional(engine):
    """La imagen grande se reduce manteniendo la proporción dentro del límite."""
    image = Image.new("RGB", (2400, 1200), color=(50, 60, 70))
    variant = Variant(name="test", max_width=1200, max_height=None, quality=80, method=6)
    optimized, w, h = engine.optimize(image, variant)

    assert w == 1200
    assert h == 600  # proporción 2:1 mantenida


def test_no_ampliar_imagenes_pequenas(engine):
    """Una imagen pequeña no se amplía aunque el límite sea mayor."""
    image = Image.new("RGB", (200, 150), color=(5, 6, 7))
    variant = Variant(name="test", max_width=1200, max_height=1200, quality=80, method=6)
    optimized, w, h = engine.optimize(image, variant)

    assert w == 200
    assert h == 150


def test_limite_de_alto_tambien_ajusta(engine):
    """Cuando solo el alto es el factor limitante, se redimensiona proporcionalmente."""
    image = Image.new("RGB", (800, 1600), color=(1, 2, 3))
    variant = Variant(name="test", max_width=None, max_height=800, quality=80, method=6)
    optimized, w, h = engine.optimize(image, variant)

    assert h == 800
    assert w == 400


def test_calidad_y_metodo_se_aplican(engine, tmp_path):
    """El motor acepta calidad y método sin errores."""
    image = Image.new("RGB", (200, 200), color=(9, 9, 9))
    out = tmp_path / "qm.webp"
    engine.save(image, out, quality=45, method=2)
    assert out.exists()
    with Image.open(out) as im:
        im.load()
        assert im.format == "WEBP"


def test_orientacion_exif_se_corrige(engine):
    """Una imagen con EXIF orientation 6 se rota al optimizar."""
    image = Image.new("RGB", (800, 600), color=(255, 0, 0))
    exif = image.getexif()
    exif[274] = 6  # Orientation: rotate 90 CW
    variant = Variant(name="test", max_width=None, max_height=None, quality=80, method=6)
    optimized, w, h = engine.optimize(image, variant)

    # Después de rotar 90°, 800x600 se convierte en 600x800
    assert w == 600
    assert h == 800
