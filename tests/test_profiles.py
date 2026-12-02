"""Pruebas de los perfiles de optimización."""

from __future__ import annotations

from image_optimizer.profiles.custom import CustomProfile
from image_optimizer.profiles.gallery_extra import GalleryExtraProfile
from image_optimizer.profiles.gallery_main import GalleryMainProfile
from image_optimizer.profiles.profile_photo import ProfilePhoto
from image_optimizer.profiles.profile_manager import ProfileManager


def test_gallery_main_genera_dos_variantes():
    perfil = GalleryMainProfile(
        desktop={"max_width": 1200, "max_height": 800, "quality": 82, "method": 6, "suffix": "_desktop"},
        mobile={"max_width": 600, "max_height": 900, "quality": 80, "method": 6, "suffix": "_mobile"},
    )
    assert perfil.name == "gallery-main"
    variantes = perfil.variants()
    assert len(variantes) == 2
    nombres = {v.name for v in variantes}
    assert nombres == {"desktop", "mobile"}
    desktop = [v for v in variantes if v.name == "desktop"][0]
    assert desktop.max_width == 1200
    assert desktop.max_height == 800
    assert desktop.quality == 82
    assert desktop.suffix == "_desktop"


def test_gallery_extra_valores_iniciales():
    perfil = GalleryExtraProfile()
    assert perfil.name == "gallery-extra"
    variantes = perfil.variants()
    assert len(variantes) == 1
    v = variantes[0]
    assert v.max_width == 900
    assert v.max_height == 1350
    assert v.quality == 80
    assert v.method == 6


def test_profile_genera_dos_variantes():
    perfil = ProfilePhoto(
        desktop={"max_width": 800, "max_height": 800, "quality": 82, "method": 6, "suffix": "_desktop"},
        mobile={"max_width": 400, "max_height": 400, "quality": 80, "method": 6, "suffix": "_mobile"},
    )
    assert perfil.name == "profile"
    variantes = perfil.variants()
    assert len(variantes) == 2


def test_custom_perfil_sencillo():
    perfil = CustomProfile(max_width=1000, max_height=1000, quality=88, method=5, suffix="")
    assert perfil.name == "custom"
    variantes = perfil.variants()
    assert len(variantes) == 1
    v = variantes[0]
    assert v.max_width == 1000
    assert v.max_height == 1000
    assert v.quality == 88
    assert v.method == 5


def test_profile_manager_lista_perfiles():
    config = {"profiles": {}}
    manager = ProfileManager(config)
    nombres = manager.list_profiles()
    assert "gallery-main" in nombres
    assert "gallery-extra" in nombres
    assert "profile" in nombres
    assert "custom" in nombres


def test_profile_manager_obtiene_desde_config():
    config = {
        "profiles": {
            "gallery-extra": {"max_width": 500, "max_height": 500, "quality": 70, "method": 4, "suffix": ""}
        }
    }
    manager = ProfileManager(config)
    perfil = manager.get("gallery-extra")
    assert perfil.name == "gallery-extra"
    v = perfil.variants()[0]
    assert v.max_width == 500
    assert v.quality == 70


def test_perfil_desconocido_da_error():
    manager = ProfileManager({"profiles": {}})
    try:
        manager.get("inexistente")
    except ValueError as exc:
        assert "inexistente" in str(exc)
    else:
        raise AssertionError("Se esperaba ValueError para perfil desconocido")


def test_anadir_perfil_no_toca_nucleo():
    """Comprobación de diseño: el núcleo (Processor) no importa perfiles concretos."""
    import image_optimizer.core.processor as processor_mod
    import inspect

    fuente = inspect.getsource(processor_mod)
    for nombre in ["GalleryMain", "GalleryExtra", "ProfilePhoto", "CustomProfile"]:
        assert nombre not in fuente, "El núcleo no debe referenciar perfiles concretos"
