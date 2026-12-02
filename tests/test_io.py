"""Pruebas de entrada/salida: escáner y gestor de rutas de salida."""

from __future__ import annotations

from pathlib import Path

import pytest

from image_optimizer.io.file_scanner import normalize_extensions, scan_images, validate_extensions
from image_optimizer.io.output_manager import OutputManager


def test_scanner_encuentra_imagenes(tmp_path):
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    (entrada / "a.jpg").write_bytes(b"")
    (entrada / "b.png").write_bytes(b"")
    (entrada / "c.txt").write_bytes(b"")
    sub = entrada / "sub"
    sub.mkdir()
    (sub / "d.webp").write_bytes(b"")

    found = scan_images(entrada)
    nombres = {p.name for p in found}
    assert nombres == {"a.jpg", "b.png", "d.webp"}


def test_scanner_no_recursivo(tmp_path):
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    sub = entrada / "sub"
    sub.mkdir()
    (entrada / "a.jpg").write_bytes(b"")
    (sub / "b.webp").write_bytes(b"")

    found = scan_images(entrada, recursive=False)
    nombres = {p.name for p in found}
    assert nombres == {"a.jpg"}


def test_scanner_carpeta_inexistente(tmp_path):
    try:
        scan_images(tmp_path / "no_existe")
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("Se esperaba FileNotFoundError")


def test_output_manager_no_sobrescribe(tmp_path):
    salida = tmp_path / "salida"
    salida.mkdir()
    # Crea un archivo previo con el mismo nombre
    previo = salida / "foto.webp"
    previo.write_bytes(b"contenido previo")

    # Como foto.webp ya existe, la ruta propuesta es foto_1.webp
    ruta1 = OutputManager.get_output_path(tmp_path / "foto.jpg", salida, suffix="")
    assert ruta1.name == "foto_1.webp"
    assert ruta1 != previo  # no sobrescribe el original

    # Crea foto_1.webp y vuelve a pedir: ahora debe ser foto_2.webp
    ruta1.write_bytes(b"contenido 1")
    ruta2 = OutputManager.get_output_path(tmp_path / "foto.jpg", salida, suffix="")
    assert ruta2.name == "foto_2.webp"
    assert ruta1 != ruta2
    # El archivo previo no se modificó
    assert previo.read_bytes() == b"contenido previo"


def test_output_path_tiene_extension_webp(tmp_path):
    salida = tmp_path / "salida"
    ruta = OutputManager.get_output_path(tmp_path / "imagen.png", salida, suffix="_desktop")
    assert ruta.suffix == ".webp"
    assert "_desktop" in ruta.name


def test_normalize_extensions_con_punto_y_sin_punto():
    """Las extensiones con o sin punto se normalizan igual."""
    assert normalize_extensions(["JPG", ".jpeg", "PNG"]) == {".jpg", ".jpeg", ".png"}


def test_normalize_extensions_minusculas():
    """Las extensiones se convierten a minúsculas."""
    assert normalize_extensions([".WEBP", ".Jpg"]) == {".webp", ".jpg"}


def test_normalize_extensions_none_devuelve_defecto():
    """Sin extensiones se usa el conjunto por defecto."""
    resultado = normalize_extensions(None)
    assert ".jpg" in resultado
    assert ".jpeg" in resultado
    assert ".png" in resultado
    assert ".webp" in resultado


def test_normalize_extensions_vacio_devuelve_defecto():
    """Lista vacía usa el conjunto por defecto."""
    assert normalize_extensions([]) == normalize_extensions(None)


def test_normalize_extensions_extension_invalida():
    """Extensión vacía o no string lanza ValueError."""
    with pytest.raises(ValueError):
        normalize_extensions([""])
    with pytest.raises(ValueError):
        normalize_extensions([123])


def test_validate_extensions_devuelve_conjunto_normalizado():
    """validate_extensions devuelve el conjunto normalizado."""
    resultado = validate_extensions([".JPG", ".PNG"])
    assert resultado == {".jpg", ".png"}


def test_scanner_usa_extensiones_desde_config(tmp_path):
    """El escáner filtra según las extensiones pasadas."""
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    (entrada / "a.jpg").write_bytes(b"")
    (entrada / "b.tiff").write_bytes(b"")
    (entrada / "c.PNG").write_bytes(b"")

    found = scan_images(entrada, extensions={".jpg", ".png"})
    nombres = {p.name for p in found}
    assert nombres == {"a.jpg", "c.PNG"}
    assert "b.tiff" not in nombres


def test_scanner_extensiones_case_insensitive(tmp_path):
    """La comparación de extensiones ignora mayúsculas/minúsculas."""
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    (entrada / "a.JPG").write_bytes(b"")
    (entrada / "b.JpEg").write_bytes(b"")

    found = scan_images(entrada, extensions={".jpg", ".jpeg"})
    assert len(found) == 2


def test_scanner_ruta_es_archivo_no_carpeta(tmp_path):
    """Si la entrada es un archivo, se lanza NotADirectoryError."""
    archivo = tmp_path / "foto.jpg"
    archivo.write_bytes(b"datos")
    try:
        scan_images(archivo)
    except NotADirectoryError:
        pass
    else:
        raise AssertionError("Se esperaba NotADirectoryError")
