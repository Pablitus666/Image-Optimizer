"""Pruebas para image_optimizer.utils.config_manager.

Prueban la gestión de configuración en modo desarrollo, portable e instalado,
usando directorios temporales y variables de entorno aisladas.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from image_optimizer.utils import config_manager as config_manager_module
from image_optimizer.utils.config_manager import (
    _appdata_config_path,
    _has_installation_marker,
    _is_frozen,
    _local_config_path,
    _mode,
    ensure_initial_config,
    load_config,
    resolve_config_path,
)


def _make_config(path: Path, content: dict | None = None) -> Path:
    """Crea un archivo config.json en la ruta dada."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if content is None:
        content = {
            "default_quality": 80,
            "default_method": 6,
            "input_extensions": [".jpg", ".jpeg", ".png", ".webp"],
            "profiles": {},
        }
    path.write_text(json.dumps(content), encoding="utf-8")
    return path


def _make_marker(path: Path) -> Path:
    """Crea el archivo marcador de instalación."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")
    return path


# ------------------------------------------------------------------ #
# Pruebas de _local_config_path
# ------------------------------------------------------------------ #
def test_local_config_path_devuelve_ruta_correcta():
    """_local_config_path() apunta a config.json en la raíz del proyecto.

    La carpeta del proyecto puede tener cualquier nombre (por ejemplo,
    durante pruebas, al descomprimir o al ejecutar desde otra ubicación).
    Por eso la expectativa se deriva de la ubicación real de este archivo,
    no de un nombre de carpeta fijo.
    """
    result = _local_config_path()
    expected = Path(__file__).resolve().parents[1] / "config.json"
    assert result == expected
    assert result.name == "config.json"


def test_local_config_path_con_base_personalizada(tmp_path):
    """_local_config_path(base_path) usa la base proporcionada."""
    base = tmp_path / "mi_app" / "image_optimizer" / "utils"
    result = _local_config_path(base)
    assert result == base.parent.parent.parent / "config.json"


# ------------------------------------------------------------------ #
# Pruebas de _appdata_config_path
# ------------------------------------------------------------------ #
def test_appdata_config_path_devuelve_ruta_correcta(monkeypatch):
    """_appdata_config_path() usa %APPDATA% si está definida."""
    monkeypatch.setenv("APPDATA", r"C:\Users\Usuario\AppData\Roaming")
    result = _appdata_config_path()
    expected = r"C:\Users\Usuario\AppData\Roaming\IMAGE OPTIMIZER\config.json"
    assert str(result).replace("/", "\\") == expected


def test_appdata_config_path_sin_appdata(monkeypatch):
    """_appdata_config_path() usa Path.home() si APPDATA no está definida."""
    monkeypatch.delenv("APPDATA", raising=False)
    result = _appdata_config_path()
    assert result.name == "config.json"
    assert result.parent.name == "IMAGE OPTIMIZER"


# ------------------------------------------------------------------ #
# Pruebas de _mode
# ------------------------------------------------------------------ #
def test_modo_desarrollo_por_defecto(monkeypatch):
    """Sin sys.frozen, el modo es 'development'."""
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert _mode() == "development"


def test_modo_portable_con_frozen_sin_marcador(monkeypatch, tmp_path):
    """Con sys.frozen pero sin marcador, el modo es 'portable'."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    # No crear marcador de instalación
    assert _mode() == "portable"


def test_modo_instalado_con_frozen_y_marcador(monkeypatch, tmp_path):
    """Con sys.frozen y marcador de instalación, el modo es 'installed'."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    exe_dir = Path(sys.executable).resolve().parent
    _make_marker(exe_dir / "IMAGE_OPTIMIZER_INSTALLED")

    try:
        assert _mode() == "installed"
    finally:
        marker = exe_dir / "IMAGE_OPTIMIZER_INSTALLED"
        if marker.exists():
            marker.unlink()


# ------------------------------------------------------------------ #
# Pruebas de _has_installation_marker
# ------------------------------------------------------------------ #
def test_has_installation_marker_falso_sin_frozen(monkeypatch):
    """Sin sys.frozen, _has_installation_marker() devuelve False."""
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert _has_installation_marker() is False


def test_has_installation_marker_falso_sin_archivo(monkeypatch):
    """Con sys.frozen pero sin marcador, _has_installation_marker() devuelve False."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert _has_installation_marker() is False


def test_has_installation_marker_verdadero_con_archivo(monkeypatch, tmp_path):
    """Con sys.frozen y marcador, _has_installation_marker() devuelve True."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    exe_dir = Path(sys.executable).resolve().parent
    marker = exe_dir / "IMAGE_OPTIMIZER_INSTALLED"
    _make_marker(marker)

    try:
        assert _has_installation_marker() is True
    finally:
        if marker.exists():
            marker.unlink()


# ------------------------------------------------------------------ #
# Pruebas de resolve_config_path
# ------------------------------------------------------------------ #
def test_resolve_config_path_desarrollo_devuelve_local(monkeypatch, tmp_path):
    """En modo desarrollo se devuelve la ruta local junto al módulo."""
    monkeypatch.delattr(sys, "frozen", raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))

    result = resolve_config_path()
    assert result == _local_config_path()


def test_resolve_config_path_portable_devuelve_appdata(monkeypatch, tmp_path):
    """En modo portable la configuración se guarda en APPDATA (EXE one-file)."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "IMAGE OPTIMIZER.exe"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))

    result = resolve_config_path()
    assert result == _appdata_config_path()


def test_resolve_config_path_instalado_devuelve_appdata(monkeypatch, tmp_path):
    """En modo instalado se devuelve la ruta de %APPDATA%."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "install" / "IMAGE OPTIMIZER.exe"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))
    exe_dir = Path(sys.executable).resolve().parent
    _make_marker(exe_dir / "IMAGE_OPTIMIZER_INSTALLED")

    appdata_cfg = _appdata_config_path()
    try:
        result = resolve_config_path()
        assert result == appdata_cfg
    finally:
        marker = exe_dir / "IMAGE_OPTIMIZER_INSTALLED"
        if marker.exists():
            marker.unlink()


# ------------------------------------------------------------------ #
# Pruebas de ensure_initial_config
# ------------------------------------------------------------------ #
def test_ensure_initial_config_portable_copia_a_appdata(monkeypatch, tmp_path):
    """En modo portable, extrae el config embebido a APPDATA sin tocar el EXE."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "IMAGE OPTIMIZER.exe"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))

    local_cfg = _local_config_path()
    _make_config(local_cfg, {"default_quality": 88})
    appdata_cfg = _appdata_config_path()

    try:
        result = ensure_initial_config()
        assert result == appdata_cfg
        assert appdata_cfg.exists()
        assert load_config(appdata_cfg)["default_quality"] == 88
    finally:
        if local_cfg.exists():
            local_cfg.unlink()


def test_ensure_initial_config_instalado_copia_si_no_existe(
    monkeypatch, tmp_path
):
    """En modo instalado, si no hay config en APPDATA se copia desde local."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "install" / "IMAGE OPTIMIZER.exe"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))
    exe_dir = Path(sys.executable).resolve().parent
    _make_marker(exe_dir / "IMAGE_OPTIMIZER_INSTALLED")

    appdata_cfg = _appdata_config_path()

    local_cfg = _local_config_path()
    _make_config(local_cfg)

    try:
        result = ensure_initial_config()
        assert result == appdata_cfg
        assert appdata_cfg.exists()
    finally:
        marker = exe_dir / "IMAGE_OPTIMIZER_INSTALLED"
        if marker.exists():
            marker.unlink()
        if appdata_cfg.exists():
            appdata_cfg.unlink()


def test_ensure_initial_config_instalado_no_sobrescribe(monkeypatch, tmp_path):
    """En modo instalado, si ya hay config en APPDATA no se sobrescribe."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "install" / "IMAGE OPTIMIZER.exe"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))
    exe_dir = Path(sys.executable).resolve().parent
    _make_marker(exe_dir / "IMAGE_OPTIMIZER_INSTALLED")

    appdata_cfg = _appdata_config_path()
    _make_config(appdata_cfg, {"default_quality": 50})

    local_cfg = _local_config_path()
    _make_config(local_cfg, {"default_quality": 90})

    try:
        result = ensure_initial_config()
        assert result == appdata_cfg
        data = json.loads(appdata_cfg.read_text(encoding="utf-8"))
        assert data["default_quality"] == 50
    finally:
        marker = exe_dir / "IMAGE_OPTIMIZER_INSTALLED"
        if marker.exists():
            marker.unlink()
        if appdata_cfg.exists():
            appdata_cfg.unlink()


# ------------------------------------------------------------------ #
# Pruebas de load_config
# ------------------------------------------------------------------ #
def test_load_config_sin_archivo_devuelve_vacio(monkeypatch, tmp_path):
    """Si no existe config en ninguna ubicación, devuelve {}."""
    monkeypatch.delattr(sys, "frozen", raising=False)
    local_cfg = tmp_path / "project" / "config.json"
    monkeypatch.setattr(config_manager_module, "_local_config_path", lambda: local_cfg)

    assert load_config() == {}


def test_load_config_con_archivo_valido(monkeypatch, tmp_path):
    """load_config() lee correctamente un archivo JSON válido."""
    monkeypatch.delattr(sys, "frozen", raising=False)
    local_cfg = tmp_path / "project" / "config.json"
    monkeypatch.setattr(config_manager_module, "_local_config_path", lambda: local_cfg)
    _make_config(local_cfg, {"default_quality": 85})

    try:
        result = load_config()
        assert result["default_quality"] == 85
    finally:
        if local_cfg.exists():
            local_cfg.unlink()


def test_load_config_json_invalido_devuelve_vacio(monkeypatch, tmp_path, capsys):
    """Si el JSON es inválido, se muestra advertencia y se devuelve {}."""
    monkeypatch.delattr(sys, "frozen", raising=False)
    local_cfg = tmp_path / "project" / "config.json"
    local_cfg.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(config_manager_module, "_local_config_path", lambda: local_cfg)
    local_cfg.write_text("{no es json valido", encoding="utf-8")

    try:
        result = load_config()
        assert result == {}
        capturado = capsys.readouterr()
        assert "no es un JSON válido" in capturado.out
    finally:
        if local_cfg.exists():
            local_cfg.unlink()


def test_load_config_con_ruta_explicita(tmp_path):
    """load_config(path) carga desde la ruta indicada."""
    cfg_path = tmp_path / "mi_config.json"
    _make_config(cfg_path, {"default_quality": 70})

    result = load_config(cfg_path)
    assert result["default_quality"] == 70


def test_load_config_con_ruta_inexistente_devuelve_vacio(tmp_path):
    """Si la ruta indicada no existe, devuelve {}."""
    resultado = load_config(tmp_path / "no_existe.json")
    assert resultado == {}


# ------------------------------------------------------------------ #
# Pruebas de separación portable vs instalado
# ------------------------------------------------------------------ #
def test_portable_usa_appdata_y_no_modifica_directorio_exe(monkeypatch, tmp_path):
    """El modo portable one-file usa APPDATA y no requiere escribir junto al EXE."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    exe_path = tmp_path / "portable" / "IMAGE OPTIMIZER.exe"
    monkeypatch.setattr(sys, "executable", str(exe_path))
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))

    appdata_cfg = _appdata_config_path()
    appdata_cfg.parent.mkdir(parents=True, exist_ok=True)
    _make_config(appdata_cfg, {"default_quality": 88})

    result = resolve_config_path()
    assert result == appdata_cfg
    result_cfg = load_config()
    assert result_cfg["default_quality"] == 88
    assert not (exe_path.parent / "config.json").exists()


def test_instalado_usa_appdata_no_local(monkeypatch, tmp_path):
    """En modo instalado se usa APPDATA, no la ruta local."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    exe_dir = Path(sys.executable).resolve().parent
    _make_marker(exe_dir / "IMAGE_OPTIMIZER_INSTALLED")

    appdata_cfg = _appdata_config_path()
    _make_config(appdata_cfg, {"default_quality": 60})

    local_cfg = _local_config_path()
    _make_config(local_cfg, {"default_quality": 90})

    try:
        result = resolve_config_path()
        assert result == appdata_cfg

        result_cfg = load_config()
        assert result_cfg["default_quality"] == 60
    finally:
        marker = exe_dir / "IMAGE_OPTIMIZER_INSTALLED"
        if marker.exists():
            marker.unlink()
        if appdata_cfg.exists():
            appdata_cfg.unlink()
        if local_cfg.exists():
            local_cfg.unlink()
