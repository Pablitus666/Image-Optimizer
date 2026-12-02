"""Fixtures y utilidades para las pruebas de IMAGE OPTIMIZER."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from image_optimizer.core.processor import Processor
from image_optimizer.engines.pillow_engine import PillowEngine
from image_optimizer.io.file_scanner import scan_images
from image_optimizer.profiles.custom import CustomProfile
from image_optimizer.profiles.gallery_extra import GalleryExtraProfile
from image_optimizer.profiles.gallery_main import GalleryMainProfile
from image_optimizer.profiles.profile_photo import ProfilePhoto
from image_optimizer.profiles.profile_manager import ProfileManager


@pytest.fixture
def engine():
    return PillowEngine()


@pytest.fixture
def processor():
    return Processor()


@pytest.fixture
def tmp_images(tmp_path):
    """Crea imágenes de prueba en una carpeta temporal y devuelve la carpeta."""
    input_dir = tmp_path / "entrada"
    input_dir.mkdir()

    def make_image(name, size, fmt="JPEG", exif_orientation=None):
        path = input_dir / name
        image = Image.new("RGB", size, color=(120, 200, 90))
        if exif_orientation is not None:
            # Inserta EXIF con orientación indicada
            from PIL import Image as _Image

            exif = image.getexif()
            exif[274] = exif_orientation  # 274 = Orientation
            image.save(path, format=fmt, exif=exif)
        else:
            image.save(path, format=fmt)
        return path

    # Imagen grande JPEG
    big = make_image("foto_grande.jpg", (2400, 1600))
    # Imagen pequeña PNG (debe no ampliarse)
    small = make_image("icono_pequeno.png", (200, 150))
    # WebP de entrada
    webp_in = make_image("entrada.webp", (1000, 700), fmt="WEBP")
    # Imagen con EXIF orientación 6 (rotar 90° CW)
    exif_img = make_image("con_exif.jpg", (800, 600), exif_orientation=6)
    # Nombre con espacios y acentos
    accented = make_image("imagen con áéíóú y espacios.jpg", (1600, 1200))

    return input_dir, {
        "big": big,
        "small": small,
        "webp_in": webp_in,
        "exif": exif_img,
        "accented": accented,
    }


@pytest.fixture
def output_dir(tmp_path):
    return tmp_path / "salida"


@pytest.fixture
def profile_manager():
    config = {
        "default_quality": 80,
        "default_method": 6,
        "profiles": {
            "gallery-main": {
                "desktop": {"max_width": 1200, "max_height": 800, "quality": 82, "method": 6, "suffix": "_desktop"},
                "mobile": {"max_width": 600, "max_height": 900, "quality": 80, "method": 6, "suffix": "_mobile"},
            },
            "gallery-extra": {"max_width": 900, "max_height": 1350, "quality": 80, "method": 6, "suffix": ""},
            "profile": {
                "desktop": {"max_width": 800, "max_height": 800, "quality": 82, "method": 6, "suffix": "_desktop"},
                "mobile": {"max_width": 400, "max_height": 400, "quality": 80, "method": 6, "suffix": "_mobile"},
            },
            "custom": {},
        },
    }
    return ProfileManager(config)


@pytest.fixture
def all_profiles(profile_manager):
    return {
        "gallery-main": profile_manager.get("gallery-main"),
        "gallery-extra": profile_manager.get("gallery-extra"),
        "profile": profile_manager.get("profile"),
        "custom": profile_manager.get("custom", max_width=800, max_height=800, quality=80, method=6, suffix=""),
    }
