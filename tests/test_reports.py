"""Pruebas del generador de informes (CSV y resumen)."""

from __future__ import annotations

from pathlib import Path

import pytest

from image_optimizer.core.processor import ImageResult
from image_optimizer.reports.report_generator import generate_csv, print_summary


def _resultado(tmp_path, nombre="foto.jpg", estado="ok"):
    salida = tmp_path / nombre
    salida.write_bytes(b"webp fake")
    return ImageResult(
        input_path=Path("/origen/foto.jpg"),
        output_path=salida,
        filename=nombre,
        original_width=2400,
        original_height=1600,
        original_size=200000,
        final_width=1200,
        final_height=800,
        final_size=80000,
        savings_bytes=120000,
        reduction_percent=60.0,
        profile="gallery-extra",
        variant="extra",
        status=estado,
        validation_ok=(estado == "ok"),
        error_message=None if estado == "ok" else "fallo de validación",
    )


def test_genera_csv_con_columnas_esperadas(tmp_path):
    resultados = [_resultado(tmp_path)]
    ruta_csv = tmp_path / "reporte.csv"
    generate_csv(resultados, ruta_csv)

    assert ruta_csv.exists()
    contenido = ruta_csv.read_text(encoding="utf-8")
    assert "nombre_archivo" in contenido
    assert "dimensiones_originales" in contenido
    assert "peso_original_bytes" in contenido
    assert "dimensiones_finales" in contenido
    assert "peso_final_bytes" in contenido
    assert "ahorro_bytes" in contenido
    assert "porcentaje_reduccion" in contenido
    assert "perfil" in contenido
    assert "estado_validacion" in contenido
    assert "foto.jpg" in contenido


def test_csv_incluye_fila_por_variante(tmp_path):
    resultados = [_resultado(tmp_path, "foto_desktop.webp"), _resultado(tmp_path, "foto_mobile.webp")]
    ruta_csv = tmp_path / "reporte.csv"
    generate_csv(resultados, ruta_csv)
    lineas = ruta_csv.read_text(encoding="utf-8").strip().splitlines()
    # Encabezado + 2 filas de datos
    assert len(lineas) == 3


def test_print_summary_no_falla(capsys, tmp_path):
    resultados = [_resultado(tmp_path), _resultado(tmp_path, estado="error")]
    print_summary(resultados)
    capturado = capsys.readouterr()
    assert "RESUMEN DEL LOTE" in capturado.out
    assert "Correctas: 1" in capturado.out
    assert "Con errores: 1" in capturado.out


def test_calculo_ahorro_y_porcentaje():
    from image_optimizer.utils.size_utils import savings_bytes, reduction_percent

    assert savings_bytes(200000, 80000) == 120000
    assert reduction_percent(200000, 80000) == 60.0
    assert reduction_percent(0, 100) == 0.0


def test_csv_incluye_metricas_de_compresion_y_estado_funcional(tmp_path):
    resultado = _resultado(tmp_path)
    resultado.compression_attempts = 3
    resultado.final_quality = 70
    resultado.compression_method = 6
    resultado.processing_time_seconds = 1.2345
    ruta_csv = tmp_path / "metricas.csv"
    generate_csv([resultado], ruta_csv)
    contenido = ruta_csv.read_text(encoding="utf-8")
    assert "estado_resultado" in contenido
    assert "intentos_compresion" in contenido
    assert "calidad_final" in contenido
    assert "metodo_compresion" in contenido
    assert "tiempo_procesamiento_segundos" in contenido
    assert "optimizado" in contenido
    assert "3,70,6,1.2345" in contenido


def test_estado_funcional_distingue_sin_ahorro_y_omitido(tmp_path):
    sin_ahorro = _resultado(tmp_path, estado="skipped")
    sin_ahorro.skip_reason = "no_benefit"
    omitido = _resultado(tmp_path, "omitida.webp", estado="skipped")
    omitido.skip_reason = "already_optimized"
    error = _resultado(tmp_path, "error.webp", estado="error")
    assert sin_ahorro.outcome_state == "sin_ahorro"
    assert omitido.outcome_state == "omitido"
    assert error.outcome_state == "error"
