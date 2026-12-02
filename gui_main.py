"""Punto de entrada para la interfaz gráfica de IMAGE OPTIMIZER."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from image_optimizer.gui.main_window import MainWindow
from image_optimizer.services.application_service import ApplicationService
from image_optimizer.utils.config_manager import ensure_initial_config, load_config


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("IMAGE OPTIMIZER")
    app.setOrganizationName("IMAGE OPTIMIZER")

    # Icono de aplicación (funciona en desarrollo y dentro del ejecutable).
    icon_base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    icon_path = icon_base / "Assets" / "icon.ico"
    if icon_path.is_file():
        from PySide6.QtGui import QIcon
        app.setWindowIcon(QIcon(str(icon_path)))

    # Cargar configuración desde %APPDATA% o junto al ejecutable
    config_path = ensure_initial_config()
    config = load_config(config_path)

    service = ApplicationService(config)

    window = MainWindow(service)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
