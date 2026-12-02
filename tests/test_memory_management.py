"""Pruebas de liberación determinista de recursos Pillow."""

from PIL import Image

import image_optimizer.core.processor as processor_module
from image_optimizer.core.image_metadata import ImageMetadata


def test_processor_cierra_imagen_fuente_y_derivada(
    processor, tmp_path, all_profiles, monkeypatch
):
    """La fuente y la imagen optimizada derivada se cierran al terminar."""
    source_path = tmp_path / "entrada.jpg"
    Image.new("RGB", (640, 480), "navy").save(source_path, format="JPEG")

    source_image = Image.open(source_path)
    source_image.load()
    metadata = ImageMetadata(
        path=source_path,
        format="JPEG",
        width=source_image.width,
        height=source_image.height,
        size_bytes=source_path.stat().st_size,
        mode=source_image.mode,
    )
    monkeypatch.setattr(
        processor_module, "load_image", lambda _path: (source_image, metadata)
    )

    engine = processor.engine_manager.get_engine("webp")
    original_optimize = engine.optimize
    derived_images = []

    def tracked_optimize(image, variant):
        optimized, width, height = original_optimize(image, variant)
        derived_images.append(optimized)
        return optimized, width, height

    monkeypatch.setattr(engine, "optimize", tracked_optimize)
    monkeypatch.setattr(
        processor.engine_manager, "get_engine", lambda _format: engine
    )

    closed_ids = set()
    original_close = Image.Image.close

    def tracked_close(image):
        closed_ids.add(id(image))
        return original_close(image)

    monkeypatch.setattr(Image.Image, "close", tracked_close)

    results = processor.process(
        source_path, tmp_path / "salida", all_profiles["gallery-extra"]
    )

    assert results
    assert id(source_image) in closed_ids
    assert derived_images
    assert all(id(image) in closed_ids for image in derived_images if image is not source_image)
    assert source_image.fp is None


def test_processor_cierra_fuente_si_se_omite_por_ya_optimizada(
    processor, tmp_path, all_profiles, monkeypatch
):
    """Los retornos anticipados también liberan la imagen fuente."""
    source_path = tmp_path / "entrada.webp"
    Image.new("RGB", (64, 64), "navy").save(source_path, format="WEBP")

    source_image = Image.open(source_path)
    source_image.load()
    metadata = ImageMetadata(
        path=source_path,
        format="WEBP",
        width=64,
        height=64,
        size_bytes=source_path.stat().st_size,
        mode=source_image.mode,
    )
    monkeypatch.setattr(
        processor_module, "load_image", lambda _path: (source_image, metadata)
    )

    results = processor.process(
        source_path,
        tmp_path / "salida",
        all_profiles["custom"],
        protections={"skip_if_already_optimized": True},
    )

    assert results
    assert all(result.status == "skipped" for result in results)
    assert source_image.fp is None
