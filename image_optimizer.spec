# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec para IMAGE OPTIMIZER.

Genera una aplicación GUI Windows de un solo archivo:
    dist/IMAGE OPTIMIZER.exe

Ejecutar desde cualquier directorio:
    pyinstaller image_optimizer.spec --clean --noconfirm
"""

from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules


PROJECT_DIR = Path(SPECPATH).resolve()
APP_ENTRY = PROJECT_DIR / "gui_main.py"

if not APP_ENTRY.is_file():
    raise FileNotFoundError(f"No se encontró el punto de entrada: {APP_ENTRY}")

# ---------------------------------------------------------------------
# Módulos Python de la aplicación
# ---------------------------------------------------------------------
app_hiddenimports = collect_submodules("image_optimizer")

# ---------------------------------------------------------------------
# Pillow: incluir plugins, datos y bibliotecas dinámicas disponibles.
# Esto permite que Pillow descubra los formatos soportados por la
# instalación utilizada para compilar (incluido AVIF si está disponible).
# ---------------------------------------------------------------------
pil_datas, pil_binaries, pil_hiddenimports = collect_all("PIL")

# ---------------------------------------------------------------------
# PySide6 / Qt WebEngine
# Los hooks oficiales de PyInstaller se encargan de recopilar los
# plugins y recursos Qt. Se declaran explícitamente los módulos usados
# por la GUI y por QWebChannel.
# ---------------------------------------------------------------------
qt_hiddenimports = [
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtWidgets",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebChannel",
]

# ---------------------------------------------------------------------
# Recursos de la aplicación
# ---------------------------------------------------------------------
datas = []

# Interfaz web local (HTML, CSS y JavaScript).
web_dir = PROJECT_DIR / "image_optimizer" / "gui" / "web"
if not web_dir.is_dir():
    raise FileNotFoundError(f"No se encontró la interfaz web: {web_dir}")

for source in web_dir.rglob("*"):
    if source.is_file():
        destination = Path("image_optimizer") / "gui" / "web" / source.relative_to(web_dir).parent
        datas.append((str(source), str(destination)))

# Recursos visuales e iconos usados por la aplicación.
assets_dir = PROJECT_DIR / "Assets"
if assets_dir.is_dir():
    for source in assets_dir.rglob("*"):
        if source.is_file():
            destination = Path("Assets") / source.relative_to(assets_dir).parent
            datas.append((str(source), str(destination)))

# config.json es un recurso obligatorio: contiene los perfiles iniciales
# y las políticas predeterminadas. Se incluye en el bundle para permitir
# inicializar instalaciones nuevas y recuperar la configuración portable.
config_file = PROJECT_DIR / "config.json"
if not config_file.is_file():
    raise FileNotFoundError(
        f"No se encontró config.json. Debe existir en la raíz del proyecto: {config_file}"
    )
datas.append((str(config_file), "."))

# ---------------------------------------------------------------------
# Análisis
# ---------------------------------------------------------------------
a = Analysis(
    [str(APP_ENTRY)],
    pathex=[str(PROJECT_DIR)],
    binaries=pil_binaries,
    datas=datas + pil_datas,
    hiddenimports=(
        app_hiddenimports
        + pil_hiddenimports
        + qt_hiddenimports
    ),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "pytest",
        "unittest",
        "tkinter",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

# ---------------------------------------------------------------------
# Ejecutable GUI de un solo archivo
# ---------------------------------------------------------------------
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="IMAGE OPTIMIZER",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(assets_dir / "icon.ico") if (assets_dir / "icon.ico").is_file() else None,
)
