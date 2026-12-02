r"""Gestión de configuración para IMAGE OPTIMIZER.

Proporciona una estrategia segura para la ubicación de config.json:

- Desarrollo (python directamente): config.json junto al módulo.
- Versión portable: config.json junto al ejecutable. Nunca se copia a %APPDATA%.
- Versión instalada: config.json se lee desde %APPDATA%\\IMAGE OPTIMIZER\\
  (ubicación escribible por el usuario sin permisos de administrador).
  Si no existe en %APPDATA%, se copia una vez desde el directorio de
  instalación. Una actualización nunca sobrescribe una configuración
  de usuario existente. La desinstalación no elimina la configuración
  de usuario en %APPDATA%.

La modalidad se detecta de la siguiente forma:
1. Si sys.frozen NO está definido → modo desarrollo.
2. Si sys.frozen está definido Y existe un archivo marcador de instalación
   junto al ejecutable → modo instalado.
3. Si sys.frozen está definido Y NO existe el marcador → modo portable.

El marcador de instalación es un archivo vacío llamado
"IMAGE_OPTIMIZER_INSTALLED" creado por el instalador Inno Setup junto al
ejecutable.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

INSTALLATION_MARKER_NAME = "IMAGE_OPTIMIZER_INSTALLED"


def _appdata_config_path() -> Path:
    r"""Devuelve la ruta de configuración en %APPDATA%\IMAGE OPTIMIZER\config.json."""
    appdata = os.environ.get("APPDATA", str(Path.home()))
    return Path(appdata) / "IMAGE OPTIMIZER" / "config.json"


def _is_frozen() -> bool:
    """Devuelve True si la aplicación se ejecuta como ejecutable empaquetado."""
    return getattr(sys, "frozen", False)


def _has_installation_marker() -> bool:
    """Detecta si existe un marcador de instalación junto al ejecutable."""
    if not _is_frozen():
        return False
    exe_dir = Path(sys.executable).resolve().parent
    return (exe_dir / INSTALLATION_MARKER_NAME).exists()


def _mode() -> str:
    """Devuelve "development", "portable" o "installed"."""
    if not _is_frozen():
        return "development"
    if _has_installation_marker():
        return "installed"
    return "portable"


def _exe_dir() -> Path:
    """Devuelve el directorio del ejecutable o del script actual."""
    if _is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _local_config_path(base_path: Path | str | None = None) -> Path:
    """Devuelve la ruta de config.json junto al ejecutable o script actual.

    Si se proporciona ``base_path`` se usa como base (útil para pruebas).
    De lo contrario se deriva de la ubicación del módulo actual o del
    ejecutable empaquetado.
    """
    if base_path is not None:
        return Path(base_path).parent.parent.parent / "config.json"

    if _is_frozen():
        return _exe_dir() / "config.json"
    return Path(__file__).resolve().parent.parent.parent / "config.json"


def resolve_config_path() -> Path:
    r"""Resuelve la ruta del archivo de configuración a usar.

    En modo portable o instalado: %APPDATA%\\IMAGE OPTIMIZER\\config.json.
    En modo desarrollo: config.json junto al script.

    Si no existe en ninguna ubicación, devuelve la ruta por defecto según
    el modo actual para que se pueda crear en la primera ejecución.
    """
    if _mode() in ("portable", "installed"):
        return _appdata_config_path()
    return _local_config_path()


def _bundled_config_path() -> Path:
    """Ubicación del config.json incluido dentro del bundle PyInstaller."""
    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir:
        return Path(bundle_dir) / "config.json"
    return _local_config_path()


def _copy_default_config(destination: Path) -> bool:
    """Copia la configuración distribuida sin sobrescribir datos del usuario."""
    source = _bundled_config_path()
    if not source.is_file() or destination.exists():
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return True


def ensure_initial_config() -> Path:
    """Asegura una configuración inicial en desarrollo, modo portable o instalado.

    - Desarrollo: usa config.json en la raíz del proyecto.
    - Portable e instalado: usa %APPDATA% y extrae allí la configuración
      distribuida únicamente durante la primera ejecución.
      La carpeta que contiene el EXE permanece con un único archivo.

    Nunca sobrescribe una configuración de usuario existente.
    """
    mode = _mode()
    local_config = _local_config_path()

    if mode == "development":
        return local_config

    appdata_config = _appdata_config_path()
    if mode == "portable":
        if not appdata_config.exists():
            _copy_default_config(appdata_config)
        return appdata_config

    if not appdata_config.exists():
        source = local_config if local_config.is_file() else _bundled_config_path()
        if source.is_file():
            appdata_config.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, appdata_config)
    return appdata_config


def load_config(path: Path | str | None = None) -> dict:
    """Carga la configuración desde la ruta indicada o la ubicación apropiada.

    Si se proporciona ``path``, se carga desde allí. De lo contrario se usa
    la ruta resuelta por :func:`resolve_config_path`.

    Si no existe configuración en ninguna ubicación, devuelve un diccionario
    vacío (el llamador debe manejar valores por defecto).

    Si el archivo existe pero no se puede leer o contiene JSON inválido, se
    muestra un mensaje claro y se devuelve un diccionario vacío sin modificar
    el archivo original.
    """
    config_path = Path(path) if path is not None else resolve_config_path()

    if not config_path.exists():
        return {}

    try:
        with open(config_path, encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as exc:
        print(
            f"Advertencia: el archivo de configuración '{config_path}' no es "
            f"un JSON válido: {exc}. Se usará configuración vacía."
        )
        return {}
    except (OSError, PermissionError) as exc:
        print(
            f"Advertencia: no se pudo leer el archivo de configuración "
            f"'{config_path}': {exc}. Se usará configuración vacía."
        )
        return {}
