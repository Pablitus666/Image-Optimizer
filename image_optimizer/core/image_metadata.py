"""Metadatos de una imagen: dimensiones, peso, formato, modo y metadatos."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class ImageMetadata:
    path: Path
    format: str
    width: int
    height: int
    size_bytes: int
    mode: str
    icc_profile: bytes | None = None
    exif: bytes | None = None

    @property
    def dimensions_text(self) -> str:
        return f"{self.width}x{self.height}"
