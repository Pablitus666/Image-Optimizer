"""Generación de informes: CSV detallado y resumen del lote."""

from __future__ import annotations

import csv
from pathlib import Path

from ..core.processor import ImageResult


CSV_HEADERS = [
    "nombre_archivo",
    "ruta_entrada",
    "dimensiones_originales",
    "peso_original_bytes",
    "dimensiones_finales",
    "peso_final_bytes",
    "ahorro_bytes",
    "porcentaje_reduccion",
    "perfil",
    "variante",
    "estado_validacion",
    "estado",
    "motivo_omitido",
    "mensaje_error",
    "estado_resultado",
    "intentos_compresion",
    "calidad_final",
    "metodo_compresion",
    "tiempo_procesamiento_segundos",
]


def _validation_label(result: ImageResult) -> str:
    """Devuelve la etiqueta de validación para el CSV.

    - `ok`: archivo generado y validado correctamente.
    - `ok`: resultado omitido intencionalmente (no hay archivo que validar,
      pero no es un error).
    - `fallo`: error real de procesamiento o validación.
    """
    if result.status == "error":
        return "fallo"
    return "ok"


def generate_csv(results: list[ImageResult], output_path: Path | str) -> Path:
    """Escribe un CSV con una fila por imagen/variante procesada."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(CSV_HEADERS)
        for result in results:
            writer.writerow(
                [
                    result.filename,
                    str(result.input_path),
                    f"{result.original_width}x{result.original_height}",
                    result.original_size,
                    f"{result.final_width}x{result.final_height}",
                    result.final_size,
                    result.savings_bytes,
                    round(result.reduction_percent, 2),
                    result.profile,
                    result.variant,
                    _validation_label(result),
                    result.status,
                    result.skip_reason or "",
                    result.error_message or "",
                    result.outcome_state,
                    result.compression_attempts,
                    result.final_quality if result.final_quality is not None else "",
                    result.compression_method if result.compression_method is not None else "",
                    round(result.processing_time_seconds, 4),
                ]
            )
    return output_path


def print_summary(results: list[ImageResult]) -> None:
    """Muestra por consola un resumen del lote procesado."""
    total = len(results)
    ok = sum(1 for r in results if r.status == "ok")
    errors = sum(1 for r in results if r.status == "error")
    skipped = sum(1 for r in results if r.status == "skipped")
    cancelled = sum(1 for r in results if r.status == "cancelled")
    optimized = sum(1 for r in results if r.outcome_state == "optimizado")
    no_savings = sum(1 for r in results if r.outcome_state == "sin_ahorro")
    original_total = sum(r.original_size for r in results)
    final_total = sum(r.final_size for r in results)
    savings = original_total - final_total

    print("\n===== RESUMEN DEL LOTE =====")
    print(f"Imágenes/variantes procesadas: {total}")
    print(f"Correctas: {ok}")
    print(f"Optimizadas: {optimized}")
    print(f"Sin ahorro: {no_savings}")
    print(f"Omitidas: {skipped - no_savings}")
    print(f"Con errores: {errors}")
    if cancelled:
        print(f"Canceladas: {cancelled}")
    print(f"Peso original total: {original_total:,} bytes")
    print(f"Peso final total:    {final_total:,} bytes")
    print(f"Ahorro total:        {savings:,} bytes")
    if original_total > 0:
        print(f"Reducción total:     {savings / original_total * 100:.2f} %")
    print("============================\n")
