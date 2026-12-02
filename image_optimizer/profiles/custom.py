"""Perfil custom: dimensiones y calidad definidas por el usuario."""

from __future__ import annotations

from .profile import Profile, Variant


class CustomProfile(Profile):
    def __init__(
        self,
        max_width: int | None = None,
        max_height: int | None = None,
        quality: int = 80,
        method: int = 6,
        suffix: str = "",
        name: str = "custom",
        **_kwargs,
    ) -> None:
        self._max_width = max_width
        self._max_height = max_height
        self._quality = quality
        self._method = method
        self._suffix = suffix
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    def variants(self) -> list[Variant]:
        return [
            Variant(
                name="custom",
                max_width=self._max_width,
                max_height=self._max_height,
                quality=self._quality,
                method=self._method,
                suffix=self._suffix,
            )
        ]
