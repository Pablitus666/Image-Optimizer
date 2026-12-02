"""Puente de comunicación entre JavaScript y Python mediante QWebChannel.

Expone de forma segura los métodos de ApplicationService que la interfaz
web necesita, sin exponer funcionalidades peligrosas del núcleo.
"""

from __future__ import annotations

from pathlib import Path
import base64
import io
import json
import tempfile

from PIL import Image, ImageOps
from typing import Callable, Optional

from PySide6.QtCore import QObject, QUrl, Slot
from PySide6.QtWidgets import QFileDialog
from PySide6.QtGui import QDesktopServices
from PySide6.QtWebChannel import QWebChannel

from image_optimizer.io.file_scanner import scan_images, validate_extensions
from image_optimizer.services.application_service import ApplicationService
from image_optimizer.utils.config_manager import resolve_config_path


class GuiBridge(QObject):
    """Puente entre JavaScript y Python para la GUI de IMAGE OPTIMIZER.

    Solo expone métodos seguros y necesarios para la interfaz:
    - Consultar perfiles y formatos disponibles.
    - Seleccionar carpetas de entrada y salida.
    - Escanear imágenes de una carpeta.
    - Iniciar y cancelar procesamiento.
    """

    def __init__(
        self,
        service: ApplicationService,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.service = service
        self._channel: Optional[QWebChannel] = None
        self._on_start_processing: Optional[Callable] = None
        self._on_select_input_folder: Optional[Callable] = None
        self._on_select_output_folder: Optional[Callable] = None
        self._on_scan_input_folder: Optional[Callable] = None

    def setup_channel(self, page) -> None:
        """Configura el QWebChannel para que JavaScript acceda al puente."""
        self._channel = QWebChannel(page)
        self._channel.registerObject("guiBridge", self)
        page.setWebChannel(self._channel)

    def set_on_start_processing(self, callback: Callable) -> None:
        """Registra el callback para iniciar el procesamiento."""
        self._on_start_processing = callback

    def set_on_select_input_folder(self, callback: Callable) -> None:
        """Registra el callback para seleccionar carpeta de entrada."""
        self._on_select_input_folder = callback

    def set_on_select_output_folder(self, callback: Callable) -> None:
        """Registra el callback para seleccionar carpeta de salida."""
        self._on_select_output_folder = callback

    def set_on_scan_input_folder(self, callback: Callable) -> None:
        """Registra el callback para escanear imágenes de una carpeta."""
        self._on_scan_input_folder = callback

    def set_on_app_ready(self, callback: Callable) -> None:
        """Registra el callback para cuando la interfaz web está lista."""
        self._on_app_ready = callback

    # ------------------------------------------------------------------ #
    # Consultas (llamables desde JavaScript)
    # ------------------------------------------------------------------ #
    @Slot(result=list)
    def listProfiles(self) -> list:
        """Devuelve lista de perfiles disponibles como [nombre, descripción]."""
        profiles = self.service.list_profiles()
        descriptions = {
            "gallery-main": "Main gallery images (desktop and mobile variants)",
            "gallery-extra": "Additional gallery images and lightboxes (max. 900x1350, quality 80, method 6)",
            "profile": "Profile photos (desktop and mobile variants)",
            "custom": "Custom dimensions and quality",
        }
        return [[name, descriptions.get(name, description)] for name, description in profiles]

    @Slot(result=list)
    def listFormats(self) -> list:
        """Devuelve lista de formatos de salida disponibles."""
        return self.service.list_output_formats()

    @Slot(result=str)
    def getConfigPath(self) -> str:
        """Devuelve la ruta del archivo config.json en uso."""
        return str(resolve_config_path())

    # ------------------------------------------------------------------ #
    # Selección de carpetas (llamables desde JavaScript)
    # ------------------------------------------------------------------ #
    @Slot(result=str)
    def selectInputFolder(self) -> str:
        """Abre un diálogo para seleccionar la carpeta de entrada."""
        if self._on_select_input_folder:
            return self._on_select_input_folder()
        return ""

    @Slot(result=str)
    def selectOutputFolder(self) -> str:
        """Abre un diálogo para seleccionar la carpeta de salida."""
        if self._on_select_output_folder:
            return self._on_select_output_folder()
        return ""

    # ------------------------------------------------------------------ #
    # Escaneo de imágenes (llamables desde JavaScript)
    # ------------------------------------------------------------------ #
    @Slot(str, result=list)
    def scanInputFolder(self, folder_path: str) -> list:
        """Escanea una carpeta y devuelve la lista de imágenes encontradas."""
        if self._on_scan_input_folder:
            return self._on_scan_input_folder(folder_path)
        return []

    # ------------------------------------------------------------------ #
    # Procesamiento (llamables desde JavaScript)
    # ------------------------------------------------------------------ #
    @Slot(str, str, str, str, "QVariant", "QVariant", "QVariant")
    def startProcessing(
        self,
        input_dir: str,
        output_dir: str,
        profile_name: str,
        output_format: str,
        profile_overrides: object,
        metadata_options: object,
        selected_files: object,
    ) -> None:
        """Inicia el procesamiento por lotes desde la interfaz web."""
        if self._on_start_processing:
            self._on_start_processing(
                input_dir,
                output_dir,
                profile_name,
                output_format,
                profile_overrides or {},
                metadata_options or {},
                selected_files if isinstance(selected_files, list) else [],
            )

    @Slot(str, str, int, str, "QVariant", result=str)
    def previewImage(self, image_path: str, output_format: str, quality: int,
                     profile_name: str, profile_overrides: object) -> str:
        """Genera una comparación ligera original/optimizada para la vista previa."""
        try:
            path = Path(image_path).expanduser().resolve(strict=True)
            if not path.is_file():
                raise ValueError("The selected file does not exist.")
            overrides = dict(profile_overrides or {})
            overrides["quality_override"] = max(0, min(100, int(quality)))
            profile = self.service.profile_manager.get(profile_name, **overrides)
            variants = profile.variants()
            if not variants:
                raise ValueError("The selected profile has no variants.")
            variant = variants[0]
            engine = self.service.engine_manager.get_engine(output_format)
            with Image.open(path) as source:
                source.load()
                original = ImageOps.exif_transpose(source.copy())
            original_size = path.stat().st_size
            # Limitar la muestra a 900 px para mantener rápida la interfaz.
            original.thumbnail((900, 900), Image.Resampling.LANCZOS)
            optimized, width, height = engine.optimize(original.copy(), variant)
            with tempfile.TemporaryDirectory(prefix="image_optimizer_preview_") as preview_dir:
                preview_path = Path(preview_dir) / ("preview" + engine.get_output_extension())
                engine.save(optimized, preview_path, quality, variant.method)
                encoded = preview_path.read_bytes()
            preview_format = "image/avif" if output_format == "avif" else (
                "image/webp" if output_format == "webp" else
                "image/png" if output_format == "png" else "image/jpeg")
            original_buffer = io.BytesIO()
            has_alpha = ("A" in original.getbands()) or (
                original.mode == "P" and "transparency" in original.info
            )
            original_format = "PNG" if has_alpha else "JPEG"
            original_for_preview = original.convert("RGBA") if has_alpha else original.convert("RGB")
            original_for_preview.save(original_buffer, format=original_format, quality=90)
            return json.dumps({
                "original": "data:image/" + original_format.lower() + ";base64," + base64.b64encode(original_buffer.getvalue()).decode("ascii"),
                "optimized": "data:" + preview_format + ";base64," + base64.b64encode(encoded).decode("ascii"),
                "original_size": original_size, "preview_size": len(encoded),
                "width": width, "height": height, "format": output_format.upper()
            })
        except Exception as exc:
            return json.dumps({"error": str(exc)})

    @Slot(str, result=str)
    def openOutputFolder(self, folder_path: str) -> str:
        """Abre en el Explorador la carpeta donde se guardaron los resultados."""
        path = Path(folder_path).expanduser()
        if not path.exists() or not path.is_dir():
            return f"Output folder not found: {path}"
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve()))):
            return f"Windows could not open the output folder: {path}"
        return ""

    @Slot()
    def requestCancel(self) -> None:
        """Solicita la cancelación del procesamiento en curso."""
        self.service.request_cancel()

    @Slot()
    def isProcessing(self) -> bool:
        """Devuelve True si hay un procesamiento activo."""
        return self.service.processor._cancel_event is not None

    @Slot()
    def markAsReady(self) -> None:
        """Notifica que la interfaz web está lista para recibir llamadas."""
        if self._on_app_ready:
            self._on_app_ready()
