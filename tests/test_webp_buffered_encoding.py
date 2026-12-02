"""Pruebas de codificación WebP en buffer para reducir escrituras intermedias."""

from __future__ import annotations

from tempfile import SpooledTemporaryFile

from PIL import Image

from image_optimizer.engines.webp_engine import WebPEngine


def test_webp_engine_accepts_seekable_binary_stream():
    engine = WebPEngine()
    image = Image.new("RGB", (96, 64), (35, 110, 180))
    try:
        with SpooledTemporaryFile(max_size=1024, mode="w+b") as stream:
            engine.save(image, stream, quality=82, method=6)
            assert stream.tell() > 0
            stream.seek(0)
            with Image.open(stream) as encoded:
                encoded.load()
                assert encoded.format == "WEBP"
                assert encoded.size == image.size
    finally:
        image.close()


def test_processor_uses_buffer_for_webp_adaptive_encoding(
    processor, tmp_images, output_dir, all_profiles, monkeypatch
):
    """El flujo WebP pasa streams al motor y produce un archivo validado."""
    from image_optimizer.engines.webp_engine import WebPEngine

    entrada, datos = tmp_images
    profile = all_profiles["gallery-extra"]
    engine = processor.engine_manager.get_engine("webp")
    original_save = engine.save
    received_streams = []

    def tracked_save(image, output, quality, method, **kwargs):
        received_streams.append(
            hasattr(output, "write") and hasattr(output, "seek")
        )
        return original_save(image, output, quality, method, **kwargs)

    monkeypatch.setattr(engine, "save", tracked_save)
    results = processor.process(datos["big"], output_dir, profile)

    assert results
    assert results[0].status == "ok"
    assert results[0].validation_ok is True
    assert received_streams
    assert all(received_streams)
    assert results[0].output_path is not None
    assert results[0].output_path.exists()
