"""Perfil gallery-extra: imágenes adicionales y lightboxes.

Valores iniciales: máximo 900 x 1350 px, calidad 80, método 6.
"""

from __future__ import annotations

from .profile import Profile, Variant


class GalleryExtraProfile(Profile):
    def __init__(
        self,
        max_width: int = 900,
        max_height: int = 1350,
        quality: int = 80,
        method: int = 6,
        suffix: str = "",
        **_kwargs,
    ) -> None:
        self._max_width = max_width
        self._max_height = max_height
        self._quality = quality
        self._method = method
        self._suffix = suffix

    @property
    def name(self) -> str:
        return "gallery-extra"

    def variants(self) -> list[Variant]:
        return [
            Variant(
                name="extra",
                max_width=self._max_width,
                max_height=self._max_height,
                quality=self._quality,
                method=self._method,
                suffix=self._suffix,
            )
        ]
