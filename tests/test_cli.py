"""Pruebas de nivel CLI: listado de perfiles, validación de carpetas y códigos de salida."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest
from PIL import Image

from main import main


def _make_valid_image(path: Path, size: tuple[int, int] = (800, 600)) -> Path:
    Image.new("RGB", size, color=(100, 150, 200)).save(path, format="JPEG")
    return path


def _make_fake_image(path: Path) -> Path:
    """Archivo con extensión de imagen pero contenido inválido."""
    path.write_bytes(b"esto no es una imagen")
    return path


# ------------------------------------------------------------------ #
# A: Listado de perfiles sin entrada/salida
# ------------------------------------------------------------------ #
def test_list_profiles_sin_entrada_nor_salida():
    """Listar perfiles no requiere -i ni -o."""
    ret = main(["--list-profiles"])
    assert ret == 0


def test_list_profiles_muestra_nombres_esperados(capsys):
    """El listado incluye los cuatro perfiles esperados."""
    ret = main(["--list-profiles"])
    assert ret == 0
    capturado = capsys.readouterr()
    for nombre in ["gallery-main", "gallery-extra", "profile", "custom"]:
        assert nombre in capturado.out


# ------------------------------------------------------------------ #
# B: Validación de carpetas de entrada
# ------------------------------------------------------------------ #
def test_carpeta_entrada_inexistente(tmp_path, capsys):
    """Carpeta de entrada que no existe: mensaje claro, salida != 0."""
    inexistente = tmp_path / "no_existe"
    salida = tmp_path / "salida"
    ret = main(["-i", str(inexistente), "-o", str(salida), "-p", "gallery-extra"])
    assert ret != 0
    capturado = capsys.readouterr()
    assert "no existe" in capturado.out.lower() or "no encontrado" in capturado.out.lower()


def test_entrada_es_archivo_no_carpeta(tmp_path, capsys):
    """La entrada apunta a un archivo: error claro, salida != 0."""
    archivo = tmp_path / "foto.jpg"
    _make_valid_image(archivo)
    salida = tmp_path / "salida"
    ret = main(["-i", str(archivo), "-o", str(salida), "-p", "gallery-extra"])
    assert ret != 0
    capturado = capsys.readouterr()
    assert "carpeta" in capturado.out.lower()


# ------------------------------------------------------------------ #
# B: Carpeta sin imágenes compatibles
# ------------------------------------------------------------------ #
def test_carpeta_sin_imagenes_compatibles(tmp_path, capsys):
    """Carpeta con archivos pero sin imágenes compatibles: error claro."""
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    (entrada / "documento.txt").write_text("hola")
    (entrada / "datos.csv").write_text("a,b")
    salida = tmp_path / "salida"
    ret = main(["-i", str(entrada), "-o", str(salida), "-p", "gallery-extra"])
    assert ret != 0
    capturado = capsys.readouterr()
    assert "no se encontraron" in capturado.out.lower()


# ------------------------------------------------------------------ #
# B: Carpeta de salida sin permisos de escritura
# ------------------------------------------------------------------ #
@pytest.mark.skipif(os.name != "posix" or (hasattr(os, "geteuid") and os.geteuid() == 0), reason="Requiere POSIX y usuario sin privilegios de root")
def test_salida_sin_permisos_escritura(tmp_path, capsys):
    """Carpeta de salida sin escritura: error claro, salida != 0."""
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    _make_valid_image(entrada / "foto.jpg")
    salida = tmp_path / "salida_sin_permisos"
    salida.mkdir()
    os.chmod(salida, stat.S_IRUSR | stat.S_IXUSR)  # solo lectura y ejecución
    try:
        ret = main(["-i", str(entrada), "-o", str(salida), "-p", "gallery-extra"])
        assert ret != 0
    finally:
        os.chmod(salida, stat.S_IRWXU)


# ------------------------------------------------------------------ #
# C: Códigos de salida
# ------------------------------------------------------------------ #
def test_codigo_salida_todo_ok(tmp_path, capsys):
    """Todas las imágenes procesadas correctamente: salida 0."""
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    _make_valid_image(entrada / "foto1.jpg")
    _make_valid_image(entrada / "foto2.png")
    salida = tmp_path / "salida"
    ret = main(["-i", str(entrada), "-o", str(salida), "-p", "gallery-extra"])
    assert ret == 0


def test_codigo_salida_con_errores_parciales(tmp_path, capsys):
    """Algunas imágenes fallan: salida != 0, informe CSV se conserva."""
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    _make_valid_image(entrada / "valida.jpg")
    _make_fake_image(entrada / "invalida.jpg")
    salida = tmp_path / "salida"
    ret = main(["-i", str(entrada), "-o", str(salida), "-p", "gallery-extra"])
    assert ret != 0

    # El CSV se genera aunque haya errores parciales
    csv_path = salida / "reporte_optimizacion.csv"
    assert csv_path.exists()
    contenido = csv_path.read_text(encoding="utf-8")
    assert "valida.jpg" in contenido
    assert "invalida.jpg" in contenido

    capturado = capsys.readouterr()
    assert "error" in capturado.out.lower()


def test_codigo_salida_perfil_desconocido(capsys):
    """Perfil desconocido: salida != 0."""
    ret = main(["-i", "/tmp", "-o", "/tmp", "-p", "inexistente"])
    assert ret != 0


def test_codigo_salida_sin_perfil(capsys):
    """Falta -p/--profile: salida != 0."""
    ret = main(["-i", "/tmp", "-o", "/tmp"])
    assert ret != 0


def test_codigo_salida_sin_entrada(capsys):
    """Falta -i/--input: salida != 0."""
    ret = main(["-o", "/tmp", "-p", "gallery-extra"])
    assert ret != 0


def test_codigo_salida_sin_salida(capsys):
    """Falta -o/--output: salida != 0."""
    ret = main(["-i", "/tmp", "-p", "gallery-extra"])
    assert ret != 0
