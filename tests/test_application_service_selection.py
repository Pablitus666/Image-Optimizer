from pathlib import Path

from image_optimizer.core.processor import BatchResult
from image_optimizer.services.application_service import ApplicationService


class _ProcessorStub:
    def __init__(self):
        self.received = None

    def set_cancel_event(self, event):
        pass

    def process_batch(self, images, output_dir, profile, **kwargs):
        self.received = list(images)
        return BatchResult(results=[], total_files=len(images))


def test_process_batch_uses_only_explicit_selected_files(tmp_path, monkeypatch):
    input_dir = tmp_path / "entrada"
    input_dir.mkdir()
    selected = input_dir / "seleccionada.jpg"
    unselected = input_dir / "no_seleccionada.jpg"
    invalid = input_dir / "documento.txt"
    for path in (selected, unselected, invalid):
        path.write_bytes(b"test")

    service = ApplicationService({"input_extensions": [".jpg"]})
    processor = _ProcessorStub()
    service.processor = processor
    service.profile_manager.get = lambda *args, **kwargs: object()

    def unexpected_scan(*args, **kwargs):
        raise AssertionError("No debe escanearse la carpeta con selección explícita")

    monkeypatch.setattr(
        "image_optimizer.services.application_service.scan_images", unexpected_scan
    )

    service.process_batch(
        input_dir,
        tmp_path / "salida",
        "gallery-extra",
        selected_files=[selected, unselected.parent / "ausente.jpg", invalid, selected],
    )

    assert processor.received == [selected.resolve()]


def test_process_batch_sigue_escaneando_cuando_no_hay_seleccion_explicita(
    tmp_path, monkeypatch
):
    input_dir = tmp_path / "entrada"
    input_dir.mkdir()
    found = input_dir / "carpeta.jpg"
    found.write_bytes(b"test")

    service = ApplicationService({})
    processor = _ProcessorStub()
    service.processor = processor
    service.profile_manager.get = lambda *args, **kwargs: object()
    monkeypatch.setattr(
        "image_optimizer.services.application_service.scan_images",
        lambda folder, extensions=None: [found],
    )

    service.process_batch(input_dir, tmp_path / "salida", "gallery-extra")

    assert processor.received == [found]
