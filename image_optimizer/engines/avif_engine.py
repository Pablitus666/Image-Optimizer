"""Motor de salida AVIF basado en el soporte AVIF de Pillow."""

from __future__ import annotations
from pathlib import Path
from PIL import Image
from .base import ImageEngine


class AVIFEngine(ImageEngine):
    FORMAT_NAME = "avif"
    OUTPUT_EXTENSION = ".avif"

    def _prepare_mode(self, image: Image.Image) -> Image.Image:
        if image.mode in ("RGBA", "RGB"):
            return image
        if image.mode in ("LA", "P") and (image.mode == "LA" or "transparency" in image.info):
            return image.convert("RGBA")
        return image.convert("RGB")

    def save(self, image: Image.Image, output_path: Path | str, quality: int, method: int,
             icc_profile: bytes | None = None, exif: bytes | None = None, **_kwargs) -> None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        options = {"format": "AVIF", "quality": max(0, min(100, int(quality))),
                   "speed": max(0, min(10, 10 - int(method) * 10 // 6))}
        if icc_profile is not None:
            options["icc_profile"] = icc_profile
        if exif is not None:
            options["exif"] = exif
        image.save(output_path, **options)

    def validate_output(self, path: Path | str, expected_width: int | None = None,
                        expected_height: int | None = None) -> bool:
        output_path = Path(path)
        if not output_path.exists() or output_path.stat().st_size <= 0:
            return False
        try:
            with Image.open(output_path) as image:
                image.load()
                return (image.format == "AVIF" and
                        (expected_width is None or image.width == expected_width) and
                        (expected_height is None or image.height == expected_height))
        except Exception:
            return False
