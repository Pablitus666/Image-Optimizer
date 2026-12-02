"""Utilidades para calcular tamaños y porcentajes de reducción."""

from __future__ import annotations


def bytes_to_human(size_bytes: int) -> str:
    """Convierte bytes a una cadena legible (KB, MB)."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def reduction_percent(original: int, final: int) -> float:
    """Porcentaje de reducción entre el peso original y el final."""
    if original <= 0:
        return 0.0
    return max(0.0, (original - final) / original * 100.0)


def savings_bytes(original: int, final: int) -> int:
    """Bytes ahorrados (puede ser negativo si el archivo crece)."""
    return original - final
