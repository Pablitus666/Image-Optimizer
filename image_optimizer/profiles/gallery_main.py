"""Perfil gallery-main: imágenes principales de galería.

Genera dos variantes: escritorio y móvil, con dimensiones configurables.
"""

from __future__ import annotations

from .profile import Profile, Variant


class GalleryMainProfile(Profile):
    def __init__(self, desktop: dict, mobile: dict) -> None:
        self._desktop = self._variant("desktop", desktop)
        self._mobile = self._variant("mobile", mobile)

    @staticmethod
    def _variant(name: str, config: dict) -> Variant:
        return Variant(
            name=name,
            max_width=config.get("max_width"),
            max_height=config.get("max_height"),
            quality=int(config.get("quality", 80)),
            method=int(config.get("method", 6)),
            suffix=config.get("suffix", f"_{name}"),
        )

    @property
    def name(self) -> str:
        return "gallery-main"

    def variants(self) -> list[Variant]:
        return [self._desktop, self._mobile]
