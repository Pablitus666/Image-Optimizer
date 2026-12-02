"""Ventana principal de IMAGE OPTIMIZER con Qt WebEngine."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PySide6.QtCore import QUrl, Qt, QTimer, QMimeData, Slot
from PySide6.QtGui import QIcon, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QFileDialog, QMainWindow, QMessageBox
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView

from image_optimizer.io.file_scanner import scan_images, validate_extensions
from image_optimizer.services.application_service import ApplicationService
from image_optimizer.gui.worker import ProcessingManager
from image_optimizer.gui.bridge import GuiBridge


SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".avif"}


def _resolve_app_icon_path() -> Path:
    """Resuelve el icono tanto en desarrollo como en el ejecutable PyInstaller."""
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return base_path / "Assets" / "icon.ico"




class DropAwareWebEngineView(QWebEngineView):
    """QWebEngineView que reenvía los drops del Explorador a la ventana."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.drop_callback = None

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        if event.mimeData().hasUrls() and callable(self.drop_callback):
            self.drop_callback(event)
        else:
            event.ignore()


class MainWindow(QMainWindow):
    """Ventana principal de IMAGE OPTIMIZER.

    Combina una interfaz web moderna (HTML/CSS/JS) con el motor de
    procesamiento de IMAGE OPTIMIZER mediante PySide6 y QWebChannel.
    Soporta drag & drop nativo de archivos y carpetas desde el Explorador
    de Windows.
    """

    def __init__(self, service: ApplicationService | None = None) -> None:
        super().__init__()

        self.service = service or ApplicationService({})
        self.bridge = GuiBridge(self.service)
        self.manager = ProcessingManager(self.service)

        self._last_batch_result = None
        self._processing = False
        self._pending_drop_files: list[Path] = []
        self._app_ready = False

        self.setAcceptDrops(True)

        self._setup_ui()
        self._connect_signals()

    # ------------------------------------------------------------------ #
    # Configuración de la interfaz
    # ------------------------------------------------------------------ #
    def _setup_ui(self) -> None:
        self.setWindowTitle("IMAGE OPTIMIZER")
        icon_path = _resolve_app_icon_path()
        if icon_path.is_file():
            self.setWindowIcon(QIcon(str(icon_path)))

        # Ajustar la ventana al área realmente disponible (excluye la barra
        # de tareas de Windows). Evita que la parte inferior quede fuera
        # de pantalla en monitores con resolución reducida.
        screen = QApplication.primaryScreen()
        available = screen.availableGeometry() if screen else None
        if available is not None:
            margin = 24
            target_width = min(1200, max(640, available.width() - margin))
            target_height = min(800, max(520, available.height() - margin))
            self.setMinimumSize(
                min(900, target_width),
                min(600, target_height),
            )
            self.resize(target_width, target_height)
            self.move(
                available.x() + (available.width() - target_width) // 2,
                available.y() + (available.height() - target_height) // 2,
            )
        else:
            self.setMinimumSize(900, 600)
            self.resize(1200, 800)

        # Vista web
        self.web_view = DropAwareWebEngineView()
        self.web_view.drop_callback = self._handle_drop_event
        self.setCentralWidget(self.web_view)

        # Configurar QWebChannel
        self.bridge.setup_channel(self.web_view.page())
        self.bridge.set_on_start_processing(self._start_processing_from_bridge)
        self.bridge.set_on_select_input_folder(self._select_input_folder)
        self.bridge.set_on_select_output_folder(self._select_output_folder)
        self.bridge.set_on_scan_input_folder(self._scan_input_folder)
        self.bridge.set_on_app_ready(self._on_app_ready)

        # Cargar la interfaz HTML
        html_path = Path(__file__).resolve().parent / "web" / "index.html"
        self.web_view.load(QUrl.fromLocalFile(str(html_path)))

        # Los datos iniciales se solicitan desde JavaScript mediante QWebChannel.

    # ------------------------------------------------------------------ #
    # Drag & Drop nativo
    # ------------------------------------------------------------------ #
    def _handle_drop_event(self, event: QDropEvent) -> None:
        """Recibe drops del Explorador desde el widget WebEngine visible."""
        mime = event.mimeData()
        if not mime.hasUrls():
            event.ignore()
            return
        files: list[Path] = []
        folders: list[Path] = []
        for url in mime.urls():
            local_path = url.toLocalFile()
            if not local_path:
                continue
            path = Path(local_path)
            if not path.exists():
                continue
            if path.is_dir():
                folders.append(path)
            elif path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
                files.append(path)
        if not files and not folders:
            event.ignore()
            return
        event.acceptProposedAction()

        # Si la app web aún no está lista, bufferizar los drops
        if not self._app_ready:
            self._pending_drop_files.extend(f for f in files)
            if folders:
                self._pending_drop_folders = getattr(self, '_pending_drop_folders', [])
                self._pending_drop_folders.extend(folders)
            return

        if folders:
            folder = folders[0].resolve()
            self._process_dropped_folders([folder])
            self.web_view.page().runJavaScript(
                f"window.app.setInputDirectory({json.dumps(str(folder))});"
            )
        if files:
            parents = {p.parent.resolve() for p in files}
            if len(parents) != 1:
                self._notifyError(
                    "To drop individual files, select them all from the same folder. "
                    "You can also drag and drop the entire folder."
                )
                return
            parent = next(iter(parents))
            self._process_dropped_files(files)
            self.web_view.page().runJavaScript(
                f"window.app.setInputDirectory({json.dumps(str(parent))});"
            )

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Acepta eventos de arrastrar si contienen archivos o carpetas."""
        mime = event.mimeData()
        if mime.hasUrls():
            urls = mime.urls()
            # Verificar que al menos una URL sea un archivo o carpeta válida
            has_valid = False
            for url in urls:
                path = Path(url.toLocalFile())
                if path.exists():
                    if path.is_dir() or path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
                        has_valid = True
                        break
            if has_valid:
                event.acceptProposedAction()
            else:
                event.ignore()
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:
        """Acepta el movimiento de arrastre sobre la ventana."""
        event.acceptProposedAction()

    def dragLeaveEvent(self, event) -> None:
        """Limpia el estado al salir del área de arrastre."""
        event.accept()

    def dropEvent(self, event: QDropEvent) -> None:
        """Delega el manejo del drop al procesador común (_handle_drop_event)."""
        self._handle_drop_event(event)

    def _process_dropped_folders(self, folders: list[Path]) -> None:
        """Escanea carpetas soltadas y añade las imágenes encontradas."""
        from image_optimizer.io.file_scanner import scan_images

        extensions = validate_extensions(self.service.config.get("input_extensions"))
        all_images: list[Path] = []

        for folder in folders:
            if not folder.exists() or not folder.is_dir():
                continue
            try:
                images = scan_images(folder, extensions=extensions)
                all_images.extend(images)
            except Exception:
                continue

        if all_images:
            self._add_files_to_queue(all_images)

    def _process_dropped_files(self, files: list[Path]) -> None:
        """Añade archivos individuales soltados a la cola."""
        # Leer tamaño de cada archivo
        file_infos = []
        for f in files:
            try:
                stat = f.stat()
                file_infos.append({
                    "name": f.name,
                    "path": str(f),
                    "size": stat.st_size,
                    "type": f"image/{f.suffix.lstrip('.').lower()}",
                })
            except Exception:
                continue

        if file_infos:
            # Notificar a JS para mostrar los archivos en la cola
            self.web_view.page().runJavaScript(
                f"window.app.onFilesDropped({json.dumps(file_infos)});"
            )

    def _add_files_to_queue(self, image_paths: list[Path]) -> None:
        """Añade imágenes escaneadas a la cola a través de JS."""
        file_infos = []
        for p in image_paths:
            try:
                stat = p.stat()
                file_infos.append({
                    "name": p.name,
                    "path": str(p),
                    "size": stat.st_size,
                    "type": f"image/{p.suffix.lstrip('.').lower()}",
                })
            except Exception:
                continue

        if file_infos:
            self.web_view.page().runJavaScript(
                f"window.app.onFilesDropped({json.dumps(file_infos)});"
            )

    # ------------------------------------------------------------------ #
    # Cierre de ventana con confirmación
    # ------------------------------------------------------------------ #
    def closeEvent(self, event) -> None:
        """Gestiona el cierre de la ventana durante procesamiento activo."""
        if self._processing:
            reply = QMessageBox.question(
                self,
                "IMAGE OPTIMIZER",
                "Processing is currently in progress. Do you want to cancel it and exit?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply == QMessageBox.Yes:
                self.manager.cancel()
                # Esperar brevemente a que se cancele
                from PySide6.QtCore import QCoreApplication
                for _ in range(100):
                    QCoreApplication.processEvents()
                    if not self._processing:
                        break
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()

    # ------------------------------------------------------------------ #
    # Señales del gestor de procesamiento
    # ------------------------------------------------------------------ #
    def _connect_signals(self) -> None:
        pass  # Las señales se conectan en el worker al iniciar

    # ------------------------------------------------------------------ #
    # Selección de carpetas (callbacks para el bridge)
    # ------------------------------------------------------------------ #
    def _select_input_folder(self) -> str:
        """Abre un diálogo para seleccionar la carpeta de entrada."""
        folder = QFileDialog.getExistingDirectory(
            self, "Select Input Folder"
        )
        return folder

    def _select_output_folder(self) -> str:
        """Abre un diálogo para seleccionar la carpeta de salida."""
        folder = QFileDialog.getExistingDirectory(
            self, "Select Output Folder"
        )
        return folder

    # ------------------------------------------------------------------ #
    # Escaneo de imágenes (callbacks para el bridge)
    # ------------------------------------------------------------------ #
    def _scan_input_folder(self, folder_path: str) -> list:
        """Escanea una carpeta y devuelve la lista de imágenes encontradas."""
        input_dir = Path(folder_path)
        if not input_dir.exists() or not input_dir.is_dir():
            return []

        extensions = validate_extensions(self.service.config.get("input_extensions"))
        images = scan_images(input_dir, extensions=extensions)

        # Devolver lista de archivos con nombre, tamaño y ruta
        result = []
        for img_path in images:
            stat = img_path.stat()
            result.append({
                "name": img_path.name,
                "path": str(img_path),
                "size": stat.st_size,
                "type": f"image/{img_path.suffix.lstrip('.').lower()}",
            })

        return result

    # ------------------------------------------------------------------ #
    # Notificaciones a la interfaz web
    # ------------------------------------------------------------------ #
    def _notifyInputFolderSelected(self, folder: str) -> None:
        """Notifica a JS que se seleccionó una carpeta de entrada y escanea imágenes."""
        self.web_view.page().runJavaScript(
            f"window.app.onInputFolderSelected({json.dumps(folder)});"
        )

    def _notifyError(self, message: str) -> None:
        self.web_view.page().runJavaScript(
            f"window.app.showError({json.dumps(message)});"
        )

    def _notifyProcessingStarted(self) -> None:
        self.web_view.page().runJavaScript("window.app.onProcessingStarted();")

    # ------------------------------------------------------------------ #
    # API pública para la interfaz web (llamada via QWebChannel)
    # ------------------------------------------------------------------ #
    def _start_processing_from_bridge(
        self,
        input_dir: str,
        output_dir: str,
        profile_name: str,
        output_format: str,
        profile_overrides: dict,
        metadata_options: dict | None = None,
        selected_files: list[str] | None = None,
    ) -> None:
        """Callback registrado en el bridge para iniciar el procesamiento."""
        self.startProcessing(
            input_dir,
            output_dir,
            profile_name,
            output_format,
            profile_overrides,
            metadata_options,
            selected_files,
        )

    def startProcessing(
        self,
        input_dir: str,
        output_dir: str,
        profile_name: str,
        output_format: str,
        profile_overrides: dict,
        metadata_options: dict | None = None,
        selected_files: list[str] | None = None,
    ) -> None:
        """Inicia el procesamiento por lotes desde la interfaz web."""
        if self._processing:
            return

        input_path = Path(input_dir)
        output_path = Path(output_dir)

        if not input_path.exists():
            self._notifyError("The input folder does not exist.")
            return

        if not input_path.is_dir():
            self._notifyError("The input path is not a folder.")
            return

        selected = [str(Path(item)) for item in (selected_files or [])]
        # Rechazar rutas fuera de la carpeta de entrada, evitando que una
        # selección manipulada procese archivos ajenos a la cola.
        valid_selected = []
        for item in selected:
            candidate = Path(item).resolve()
            try:
                candidate.relative_to(input_path.resolve())
            except ValueError:
                continue
            if candidate.is_file():
                valid_selected.append(candidate)
        if not valid_selected:
            self._notifyError("The queue does not contain any valid files to process.")
            return

        self._current_output_dir = str(output_path)
        self._processing = True

        self.manager.start(
            input_path,
            output_path,
            profile_name,
            output_format,
            profile_overrides,
            metadata_options=metadata_options,
            selected_files=valid_selected,
            on_progress=self._on_progress,
            on_finished=self._on_finished,
            on_error=self._on_error,
            on_cancelled=self._on_cancelled,
            on_started=self._on_started,
        )

    @Slot()
    def _on_started(self) -> None:
        self.web_view.page().runJavaScript("window.app.onProcessingStarted();")

    @Slot(dict)
    def _on_progress(self, info: dict) -> None:
        """Recibe información de progreso del worker."""
        # Los objetos Path (WindowsPath/POSIXPath) no son serializables
        # directamente por json.dumps. default=str los convierte a rutas
        # de texto sin alterar los demás tipos JSON (números, booleanos, etc.).
        payload = json.dumps(info, default=str)
        self.web_view.page().runJavaScript(
            f"window.app.onProgress({payload});"
        )

    @Slot(object)
    def _on_finished(self, batch_result) -> None:
        """Recibe el resultado final del procesamiento."""
        self._processing = False
        self._last_batch_result = batch_result
        payload = self._batch_result_to_dict(batch_result)
        self.web_view.page().runJavaScript(
            f"window.app.onProcessingFinished({json.dumps(payload, ensure_ascii=False)});"
        )

    @Slot(str)
    def _on_error(self, message: str) -> None:
        """Recibe un error del worker."""
        self._processing = False
        self.web_view.page().runJavaScript(
            f"window.app.onProcessingError({json.dumps(message)});"
        )

    @Slot()
    def _on_cancelled(self) -> None:
        """Recibe notificación de cancelación."""
        self._processing = False
        self.web_view.page().runJavaScript("window.app.onProcessingCancelled();")

    def _on_app_ready(self) -> None:
        """Se llama cuando la interfaz web está lista. Flushea drops pendientes."""
        self._app_ready = True
        if self._pending_drop_files:
            self._flush_pending_drops()

    def _flush_pending_drops(self) -> None:
        """Envía los archivos pendientes de drop a la interfaz web."""
        if not self._pending_drop_files:
            return
        file_infos = []
        for f in self._pending_drop_files:
            try:
                stat = f.stat()
                file_infos.append({
                    "name": f.name,
                    "path": str(f),
                    "size": stat.st_size,
                    "type": f"image/{f.suffix.lstrip('.').lower()}",
                })
            except Exception:
                continue
        if file_infos:
            self.web_view.page().runJavaScript(
                f"window.app.onFilesDropped({json.dumps(file_infos)});"
            )
        self._pending_drop_files.clear()

    @staticmethod
    def _batch_result_to_dict(result) -> dict:
        """Convierte BatchResult a diccionario serializable a JSON."""
        results = []
        for r in result.results:
            results.append({
                "filename": r.filename,
                "input_path": str(r.input_path),
                "output_path": str(r.output_path) if r.output_path else None,
                "original_width": r.original_width,
                "original_height": r.original_height,
                "original_size": r.original_size,
                "final_width": r.final_width,
                "final_height": r.final_height,
                "final_size": r.final_size,
                "savings_bytes": r.savings_bytes,
                "reduction_percent": r.reduction_percent,
                "profile": r.profile,
                "variant": r.variant,
                "status": r.status,
                "validation_ok": r.validation_ok,
                "output_format": r.output_format,
                "was_skipped": r.was_skipped,
                "skip_reason": r.skip_reason,
                "background_used": r.background_used,
                "error_message": r.error_message,
                "cancelled": r.cancelled,
                "outcome_state": r.outcome_state,
                "compression_attempts": r.compression_attempts,
                "final_quality": r.final_quality,
                "compression_method": r.compression_method,
                "processing_time_seconds": r.processing_time_seconds,
            })
        return {
            "cancelled": result.cancelled,
            "completed_files": result.completed_files,
            "total_files": result.total_files,
            "processed_variants": result.processed_variants,
            "success_count": result.success_count,
            "error_count": result.error_count,
            "skip_count": result.skip_count,
            "cancelled_count": result.cancelled_count,
            "results": results,
        }
