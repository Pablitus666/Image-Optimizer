"""Hilo de trabajo para procesamiento por lotes sin bloquear la interfaz."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import QObject, QThread, Signal

from image_optimizer.core.processor import BatchResult
from image_optimizer.services.application_service import ApplicationService


class ProcessingWorker(QObject):
    """Worker que ejecuta process_batch() en un hilo separado.

    Emite señales para que la interfaz pueda mostrar progreso, resultados
    y errores sin bloquear la UI.
    """

    # Señales emitidas desde el hilo de trabajo
    started = Signal()
    finished = Signal(object)  # BatchResult
    progress = Signal(dict)    # Información de progreso del lote
    error = Signal(str)        # Mensaje de error
    cancelled = Signal()       # Procesamiento cancelado

    def __init__(
        self,
        service: ApplicationService,
        input_dir: Path,
        output_dir: Path,
        profile_name: str,
        output_format: str,
        profile_overrides: dict | None = None,
        metadata_options: dict | None = None,
        selected_files: list[Path | str] | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.service = service
        self.input_dir = input_dir
        self.output_dir = output_dir
        self.profile_name = profile_name
        self.output_format = output_format
        self.profile_overrides = profile_overrides or {}
        self.metadata_options = metadata_options or {}
        self.selected_files = list(selected_files) if selected_files is not None else None

    def run(self) -> None:
        """Ejecuta el procesamiento por lotes."""
        self.started.emit()

        try:
            def _on_progress(info: dict) -> None:
                self.progress.emit(info)

            batch_result = self.service.process_batch(
                self.input_dir,
                self.output_dir,
                self.profile_name,
                output_format=self.output_format,
                profile_overrides=self.profile_overrides,
                metadata_options=self.metadata_options,
                progress_callback=_on_progress,
                selected_files=self.selected_files,
            )

            # Entregar siempre el BatchResult completo, incluso si se canceló,
            # para que la GUI pueda contabilizar archivos terminados y cancelados.
            # El campo batch_result.cancelled permite distinguir ambos casos.
            self.finished.emit(batch_result)
        except Exception as exc:  # noqa: BLE001
            self.error.emit(str(exc))


class ProcessingManager:
    """Gestiona el ciclo de vida del worker en un QThread.

    Garantiza que solo haya un proceso activo a la vez y proporciona una
    API limpia para iniciar, cancelar y consultar el estado.
    """

    def __init__(self, service: ApplicationService) -> None:
        self.service = service
        self._thread: QThread | None = None
        self._worker: ProcessingWorker | None = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.isRunning()

    def start(
        self,
        input_dir: Path,
        output_dir: Path,
        profile_name: str,
        output_format: str,
        profile_overrides: dict | None = None,
        metadata_options: dict | None = None,
        selected_files: list[Path | str] | None = None,
        on_progress: Callable[[dict], None] | None = None,
        on_finished: Callable[[BatchResult], None] | None = None,
        on_error: Callable[[str], None] | None = None,
        on_cancelled: Callable[[], None] | None = None,
        on_started: Callable[[], None] | None = None,
    ) -> None:
        """Inicia el procesamiento en un hilo separado."""
        if self.is_running:
            return

        self._thread = QThread()
        self._worker = ProcessingWorker(
            self.service,
            input_dir,
            output_dir,
            profile_name,
            output_format,
            profile_overrides,
            metadata_options,
            selected_files,
        )
        self._worker.moveToThread(self._thread)

        # Conectar señales
        self._thread.started.connect(self._worker.run)
        # Conectar directamente a slots enlazados de MainWindow. Qt detecta
        # el QObject receptor y entrega las señales mediante queued connection
        # en el hilo GUI; no usar lambdas aquí porque podrían ejecutarse en el
        # hilo de trabajo y llamar runJavaScript() desde el hilo incorrecto.
        if on_started:
            self._worker.started.connect(on_started)
        if on_progress:
            self._worker.progress.connect(on_progress)
        self._worker.finished.connect(self._on_finished)
        if on_finished:
            self._worker.finished.connect(on_finished)
        if on_cancelled:
            self._worker.cancelled.connect(on_cancelled)
        if on_error:
            self._worker.error.connect(on_error)

        # Limpieza al terminar
        self._worker.finished.connect(self._thread.quit)
        self._worker.error.connect(self._thread.quit)
        self._worker.cancelled.connect(self._thread.quit)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.error.connect(self._worker.deleteLater)
        self._worker.cancelled.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._cleanup)

        self._thread.start()

    def _on_finished(self, batch_result: BatchResult) -> None:
        """Guarda el resultado para que la interfaz pueda consultarlo."""
        self._last_result = batch_result

    def _cleanup(self) -> None:
        """Limpia referencias al thread y worker."""
        self._worker = None
        self._thread = None

    def cancel(self) -> None:
        """Solicita la cancelación del procesamiento en curso."""
        if self.service:
            self.service.request_cancel()

    def get_last_result(self) -> BatchResult | None:
        """Devuelve el último resultado de procesamiento."""
        return getattr(self, "_last_result", None)
