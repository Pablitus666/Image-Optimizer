#!/usr/bin/env python3
"""Benchmark reproducible de escalabilidad para IMAGE OPTIMIZER v12.

Ejemplo (Windows PowerShell):
  python tools/benchmark_scalability.py --input "D:\\Fotos_Benchmark" --work-dir "D:\\Benchmark_IMAGE_OPTIMIZER_v12"

El script crea conjuntos temporales mediante hard links (copia si no es posible),
lanza la CLI en procesos separados y mide el pico de Working Set del proceso
hijo. Nunca escribe ni modifica los archivos originales.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from ctypes import Structure, byref, c_size_t, c_ulong, c_void_p, sizeof
from pathlib import Path
from typing import Iterable

from PIL import Image, UnidentifiedImageError

SUPPORTED = {".jpg", ".jpeg", ".png", ".webp", ".avif"}
CSV_COLUMNS = {
    "filename": "nombre_archivo",
    "input": "ruta_entrada",
    "original_dimensions": "dimensiones_originales",
    "final_dimensions": "dimensiones_finales",
    "validation": "estado_validacion",
    "status": "estado",
    "final_size": "peso_final_bytes",
    "seconds": "tiempo_procesamiento_segundos",
}


class PROCESS_MEMORY_COUNTERS_EX(Structure):
    _fields_ = [
        ("cb", c_ulong),
        ("PageFaultCount", c_ulong),
        ("PeakWorkingSetSize", c_size_t),
        ("WorkingSetSize", c_size_t),
        ("QuotaPeakPagedPoolUsage", c_size_t),
        ("QuotaPagedPoolUsage", c_size_t),
        ("QuotaPeakNonPagedPoolUsage", c_size_t),
        ("QuotaNonPagedPoolUsage", c_size_t),
        ("PagefileUsage", c_size_t),
        ("PeakPagefileUsage", c_size_t),
        ("PrivateUsage", c_size_t),
    ]


def peak_working_set_bytes(process: subprocess.Popen) -> int | None:
    """Obtiene el pico real de Working Set en Windows, sin dependencia extra."""
    if os.name != "nt":
        return None
    PROCESS_QUERY_INFORMATION = 0x0400
    PROCESS_VM_READ = 0x0010
    import ctypes
    kernel32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi
    kernel32.OpenProcess.restype = c_void_p
    handle = kernel32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, process.pid)
    if not handle:
        return None
    try:
        counters = PROCESS_MEMORY_COUNTERS_EX()
        counters.cb = sizeof(counters)
        ok = psapi.GetProcessMemoryInfo(handle, byref(counters), counters.cb)
        return int(counters.PeakWorkingSetSize) if ok else None
    finally:
        kernel32.CloseHandle(handle)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def discover_images(folder: Path) -> list[Path]:
    images: list[Path] = []
    for path in sorted(folder.iterdir(), key=lambda p: p.name.casefold()):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED:
            continue
        try:
            with Image.open(path) as im:
                im.verify()
            images.append(path)
        except (OSError, UnidentifiedImageError, ValueError):
            print(f"[AVISO] Se ignora imagen no válida: {path.name}")
    return images


def dimensions(path: Path) -> tuple[int, int]:
    with Image.open(path) as im:
        return im.size


def stage_inputs(files: list[Path], destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for source in files:
        target = destination / source.name
        try:
            os.link(source, target)
        except OSError:
            shutil.copy2(source, target)


def read_report(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def validate_outputs(rows: list[dict[str, str]], output_dir: Path) -> tuple[int, int, list[str]]:
    valid = 0
    errors = 0
    problems: list[str] = []
    for row in rows:
        status = row.get(CSV_COLUMNS["status"], "")
        if status == "error":
            errors += 1
            problems.append(f"{row.get(CSV_COLUMNS['filename'], '?')}: error de procesamiento")
            continue
        if status == "skipped":
            # Omitir por política de calidad no es un archivo corrupto.
            continue
        filename = row.get(CSV_COLUMNS["filename"], "")
        output = output_dir / filename
        if not output.is_file():
            errors += 1
            problems.append(f"{filename}: no existe el archivo de salida")
            continue
        try:
            with Image.open(output) as im:
                actual = f"{im.width}x{im.height}"
                im.verify()
            expected = row.get(CSV_COLUMNS["final_dimensions"], "")
            validation = row.get(CSV_COLUMNS["validation"], "")
            if actual != expected or validation != "ok":
                raise ValueError(f"dimensiones {actual} (CSV: {expected}), validación={validation}")
            valid += 1
        except Exception as exc:  # incluye fallos de lectura/decodificación
            errors += 1
            problems.append(f"{filename}: {exc}")
    return valid, errors, problems


def run_case(project_root: Path, files: list[Path], count: int, work_dir: Path,
             quality: int, method: int) -> dict:
    case_root = work_dir / f"lote_{count}"
    if case_root.exists():
        raise FileExistsError(f"Ya existe {case_root}; use una carpeta --work-dir nueva para no sobrescribir resultados previos.")
    input_dir = case_root / "entrada"
    output_dir = case_root / "salida"
    input_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    stage_inputs(files[:count], input_dir)

    before = {p.name: sha256(p) for p in files[:count]}
    log_path = case_root / "consola.log"
    report_path = output_dir / "reporte_optimizacion.csv"
    command = [
        sys.executable, str(project_root / "main.py"),
        "--input", str(input_dir), "--output", str(output_dir),
        "--profile", "custom", "--format", "webp",
        "--calidad", str(quality), "--metodo", str(method),
    ]

    started = time.perf_counter()
    with log_path.open("w", encoding="utf-8", errors="replace") as log:
        process = subprocess.Popen(command, cwd=project_root, stdout=log,
                                   stderr=subprocess.STDOUT)
        return_code = process.wait()
        peak_bytes = peak_working_set_bytes(process)
    elapsed = time.perf_counter() - started

    if not report_path.is_file():
        tail = log_path.read_text(encoding="utf-8", errors="replace")[-4000:]
        raise RuntimeError(f"No se generó el CSV para el lote {count}.\n{tail}")

    rows = read_report(report_path)
    valid, output_errors, problems = validate_outputs(rows, output_dir)
    after = {p.name: sha256(p) for p in files[:count]}
    originals_intact = before == after
    per_image = [float(row.get(CSV_COLUMNS["seconds"], 0) or 0) for row in rows]
    high_res = 0
    megapixels: list[float] = []
    for path in files[:count]:
        width, height = dimensions(path)
        mp = width * height / 1_000_000
        megapixels.append(mp)
        if 20 <= mp <= 50:
            high_res += 1

    summary = {
        "lote_imagenes": count,
        "filas_csv": len(rows),
        "correctas_y_verificadas": valid,
        "errores_salida_o_proceso": output_errors,
        "codigo_salida_cli": return_code,
        "originales_intactos_sha256": originals_intact,
        "imagenes_20_a_50_mp": high_res,
        "megapixeles_min": round(min(megapixels), 2) if megapixels else None,
        "megapixeles_max": round(max(megapixels), 2) if megapixels else None,
        "tiempo_total_segundos": round(elapsed, 3),
        "tiempo_promedio_procesamiento_segundos": round(sum(per_image) / len(per_image), 4) if per_image else 0,
        "ram_maxima_working_set_mb": round(peak_bytes / (1024 * 1024), 2) if peak_bytes else None,
        "calidad_inicial": quality,
        "metodo": method,
        "resultado": "OK" if return_code == 0 and output_errors == 0 and originals_intact and len(rows) == count else "REVISAR",
        "problemas": problems,
        "carpeta_resultados": str(case_root),
    }
    # Conservar detalle de cada archivo para auditoría posterior.
    detail_path = case_root / "detalle.csv"
    if rows:
        with detail_path.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Benchmark de escalabilidad IMAGE OPTIMIZER v12")
    parser.add_argument("--input", required=True, type=Path, help="Carpeta plana con imágenes originales")
    parser.add_argument("--work-dir", required=True, type=Path, help="Carpeta separada para resultados del benchmark")
    parser.add_argument("--counts", nargs="+", type=int, default=[10, 50, 100], help="Tamaños de lote (por defecto: 10 50 100)")
    parser.add_argument("--quality", type=int, default=85, help="Calidad inicial WebP (predeterminado: 85)")
    parser.add_argument("--method", type=int, default=6, help="Método WebP 0-6 (predeterminado: 6)")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    project_root = Path(__file__).resolve().parents[1]
    input_dir = args.input.expanduser().resolve()
    work_dir = args.work_dir.expanduser().resolve()
    if not input_dir.is_dir():
        print(f"[ERROR] No existe la carpeta de entrada: {input_dir}")
        return 2
    if args.quality < 0 or args.quality > 100 or args.method < 0 or args.method > 6:
        print("[ERROR] quality debe estar entre 0-100 y method entre 0-6")
        return 2
    counts = sorted(set(args.counts))
    if not counts or any(n <= 0 for n in counts):
        print("[ERROR] Los tamaños de lote deben ser enteros positivos")
        return 2
    if input_dir == work_dir or input_dir in work_dir.parents:
        print("[ERROR] --work-dir debe estar fuera de la carpeta de entrada")
        return 2

    images = discover_images(input_dir)
    if len(images) < max(counts):
        print(f"[ERROR] Se necesitan al menos {max(counts)} imágenes válidas; encontradas: {len(images)}")
        return 2
    work_dir.mkdir(parents=True, exist_ok=True)
    print(f"Proyecto: {project_root}")
    print(f"Entrada: {input_dir} ({len(images)} imágenes válidas)")
    print(f"Lotes: {counts}; calidad={args.quality}; método={args.method}")
    print("Nota: se miden procesos independientes; los originales se verifican con SHA-256.")

    summaries = []
    for count in counts:
        print(f"\n=== Ejecutando lote de {count} imágenes ===", flush=True)
        summary = run_case(project_root, images, count, work_dir, args.quality, args.method)
        summaries.append(summary)
        print(json.dumps({k: v for k, v in summary.items() if k not in {"problemas", "carpeta_resultados"}}, ensure_ascii=False, indent=2))
        if summary["resultado"] != "OK":
            print("[AVISO] El lote requiere revisión. Consulte consola.log y detalle.csv.")

    summary_csv = work_dir / "benchmark_resumen.csv"
    fields = [k for k, v in summaries[0].items() if not isinstance(v, (list, dict))]
    with summary_csv.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows([{k: v for k, v in item.items() if k in fields} for item in summaries])
    json_path = work_dir / "benchmark_resultados.json"
    json_path.write_text(json.dumps(summaries, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\nResumen CSV: {summary_csv}")
    print(f"Resultados JSON: {json_path}")
    if any(item["resultado"] != "OK" for item in summaries):
        return 1
    if os.name != "nt":
        print("[AVISO] RAM máxima no medida: este benchmark debe ejecutarse en Windows para la métrica Working Set.")
    if not any(item["imagenes_20_a_50_mp"] for item in summaries):
        print("[AVISO] Ninguna imagen del conjunto está entre 20 y 50 MP; la prueba de alta resolución queda pendiente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
