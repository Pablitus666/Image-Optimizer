"""Gestor de perfiles: lee la configuración e instancia el perfil solicitado.

Añadir un perfil nuevo solo requiere crear su clase y registrarla aquí; el
núcleo de procesamiento no se modifica.
"""

from __future__ import annotations

from dataclasses import replace

from .custom import CustomProfile
from .gallery_extra import GalleryExtraProfile
from .gallery_main import GalleryMainProfile
from .profile import Profile
from .profile_photo import ProfilePhoto


class _QualityOverrideProfile(Profile):
    """Envuelve un perfil para aplicar una calidad global sin alterar sus variantes."""
    def __init__(self, base: Profile, quality: int) -> None:
        self._base = base
        self._quality = max(0, min(100, int(quality)))

    @property
    def name(self) -> str:
        return self._base.name

    def variants(self):
        return [replace(variant, quality=self._quality) for variant in self._base.variants()]


class ProfileManager:
    _REGISTRY = {
        "gallery-main": GalleryMainProfile,
        "gallery-extra": GalleryExtraProfile,
        "profile": ProfilePhoto,
        "custom": CustomProfile,
    }

    _DESCRIPTIONS = {
        "gallery-main": "Imágenes principales de galerías (variantes escritorio y móvil)",
        "gallery-extra": "Imágenes adicionales y lightboxes (máx. 900x1350, calidad 80, método 6)",
        "profile": "Fotografías de perfil (variantes escritorio y móvil)",
        "custom": "Dimensiones y calidad personalizadas por el usuario",
    }

    def __init__(self, config: dict) -> None:
        self.config = config or {}
        self.profiles_config = self.config.get("profiles", {})

    def list_profiles(self) -> list[str]:
        return sorted(self._REGISTRY)

    def list_profiles_with_descriptions(self) -> list[tuple[str, str]]:
        """Devuelve lista de (nombre, descripción) ordenada por nombre."""
        return sorted(
            [(name, self._DESCRIPTIONS.get(name, "")) for name in self._REGISTRY],
            key=lambda item: item[0],
        )

    def get(self, name: str, **overrides) -> Profile:
        """Devuelve una instancia del perfil configurada con config.json
        y sobrelascribibles mediante ``overrides`` (útil para CLI/custom)."""
        if name not in self._REGISTRY:
            available = ", ".join(self._REGISTRY)
            raise ValueError(f"Perfil desconocido '{name}'. Disponibles: {available}")
        cls = self._REGISTRY[name]
        quality_override = overrides.pop("quality_override", None)
        base_cfg = self.profiles_config.get(name, {})
        merged = {**base_cfg, **overrides}
        profile = cls(**merged)
        if quality_override is not None:
            return _QualityOverrideProfile(profile, int(quality_override))
        return profile
