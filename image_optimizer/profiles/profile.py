"""Definición base de perfiles y variantes de optimización."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Variant:
    """Una variante de salida: dimensiones máximas, calidad, método y sufijo."""

    name: str
    max_width: int | None
    max_height: int | None
    quality: int
    method: int
    suffix: str = ""


class Profile(ABC):
    """Perfil de optimización. Cada perfil devuelve una lista de variantes.

    El motor no conoce los perfiles; solo recibe objetos Variant.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def variants(self) -> list[Variant]:
        ...
