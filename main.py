"""Interfaz de línea de comandos de IMAGE OPTIMIZER.

Uso habitual:
    python main.py -i entrada -o salida -p gallery-extra
    python main.py -i entrada -o salida -p custom --ancho 1200 --alto 1200 --calidad 85
    python main.py --list-profiles
    python main.py -i entrada -o salida -p gallery-main --format jpeg
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from image_optimizer.io.file_scanner import scan_images, validate_extensions
from image_optimizer.services.application_service import ApplicationService
from image_optimizer.utils.config_manager import ensure_initial_config, load_config


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="image_optimizer",
        description="Optimiza imágenes para web convirtiéndolas a varios formatos.",
    )
    parser.add_argument("-i", "--input", help="Carpeta de entrada con imágenes")
    parser.add_argument("-o", "--output", help="Carpeta de salida para las imágenes optimizadas")
    parser.add_argument(
        "-l",
        "--list-profiles",
        action="store_true",
        help="Lista los perfiles disponibles y termina",
    )
    parser.add_argument(
        "-f",
        "--list-formats",
        action="store_true",
        help="Lista los formatos de salida disponibles y termina",
    )
    parser.add_argument(
        "-p",
        "--profile",
        help="Perfil de optimización (gallery-main, gallery-extra, profile, custom)",
    )
    parser.add_argument(
        "--format",
        default="webp",
        help="Formato de salida (webp, jpeg, png). Predeterminado: webp",
    )
    parser.add_argument("--ancho", type=int, default=None, help="Ancho máximo (perfil custom)")
    parser.add_argument("--alto", type=int, default=None, help="Alto máximo (perfil custom)")
    parser.add_argument("--calidad", type=int, default=None, help="Calidad 0-100 (perfil custom)")
    parser.add_argument("--metodo", type=int, default=None, help="Método de compresión 0-6")
    parser.add_argument(
        "--config",
        default=None,
        help="Ruta al archivo config.json (por defecto, se usa %%APPDATA%% o la carpeta del ejecutable)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    # Cargar configuración desde la ruta indicada o la ubicación predeterminada
    config_path = args.config
    config = load_config(config_path)

    service = ApplicationService(config)

    # --- Listado de perfiles (independiente de entrada/salida) ---
    if args.list_profiles:
        print("Perfiles disponibles:")
        for name, description in service.list_profiles():
            print(f"  - {name}: {description}")
        return 0

    # --- Listado de formatos de salida ---
    if args.list_formats:
        print("Formatos de salida disponibles:")
        for fmt in service.list_output_formats():
            print(f"  - {fmt}")
        return 0

    # El perfil es obligatorio cuando no se lista nada
    if not args.profile:
        print("Error: se requiere -p/--profile (o -l/--list-profiles).")
        print(f"Perfiles disponibles: {', '.join(service.profile_manager.list_profiles())}")
        return 1

    # --- Validación de carpeta de entrada ---
    input_dir = Path(args.input) if args.input else None
    if not input_dir:
        print("Error: se requiere -i/--input.")
        return 1

    try:
        extensions = validate_extensions(config.get("input_extensions"))
    except ValueError as exc:
        print(f"Error de configuración: {exc}")
        return 1

    try:
        images = scan_images(input_dir, extensions=extensions)
    except FileNotFoundError as exc:
        print(f"Error: {exc}")
        return 1
    except NotADirectoryError as exc:
        print(f"Error: {exc}")
        return 1

    if not images:
        print(f"No se encontraron imágenes compatibles en: {input_dir}")
        return 1

    # --- Validación de carpeta de salida ---
    output_dir = Path(args.output) if args.output else None
    if not output_dir:
        print("Error: se requiere -o/--output.")
        return 1

    output_error = _validate_output_dir(output_dir)
    if output_error:
        print(f"Error: {output_error}")
        return 1

    # --- Validar perfil antes de procesar ---
    try:
        service.profile_manager.get(args.profile)
    except ValueError as exc:
        print(f"Error: {exc}")
        print(f"Perfiles disponibles: {', '.join(service.profile_manager.list_profiles())}")
        return 1

    # --- Sobrescribir opciones de perfil custom desde CLI ---
    profile_overrides: dict = {}
    if args.profile == "custom":
        profile_overrides = {
            "max_width": args.ancho,
            "max_height": args.alto,
            "quality": args.calidad if args.calidad is not None else config.get("default_quality", 80),
            "method": args.metodo if args.metodo is not None else config.get("default_method", 6),
            "suffix": "",
        }

    # --- Procesamiento por lotes a través de la capa de servicio ---
    def _on_progress(info: dict):
        for r in info["results"]:
            if r.status == "ok":
                print(
                    f"[OK] {r.filename} ({r.profile}/{r.variant}) -> "
                    f"{r.final_width}x{r.final_height} [{r.output_format}]"
                )
            elif r.status == "skipped":
                print(f"[SKIP] {r.filename} ({r.profile}/{r.variant}) -> {r.skip_reason}")
            elif r.status == "cancelled":
                print(f"[CANCEL] {r.filename} ({r.profile}/{r.variant})")
            else:
                print(f"[ERR] {r.filename}: {r.error_message}")

    batch_result = service.process_batch(
        input_dir,
        output_dir,
        args.profile,
        output_format=args.format,
        profile_overrides=profile_overrides,
        progress_callback=_on_progress,
    )

    # Informe CSV
    report_path = output_dir / "reporte_optimizacion.csv"
    service.generate_report(batch_result.results, report_path)
    service.print_summary(batch_result.results)
    print(f"Informe CSV generado en: {report_path}")

    # Código de salida y mensaje de cancelación
    if batch_result.cancelled:
        completed = batch_result.completed_files
        total = batch_result.total_files
        print(f"\nProcesamiento cancelado: {completed} de {total} archivos completados.")
        return 1

    errors = batch_result.errors
    if errors:
        completed = len(batch_result.results) - len(errors)
        skipped = batch_result.skip_count
        print(f"\nSe completaron {completed} de {len(batch_result.results)} tareas con {len(errors)} error(es).")
        if skipped:
            print(f"Se omitieron {skipped} tarea(s) por políticas de calidad.")
        return 1
    return 0


def _validate_output_dir(output_dir: Path) -> str | None:
    """Devuelve un mensaje de error si el directorio de salida no es usable, o None."""
    if output_dir.exists() and not output_dir.is_dir():
        return f"La ruta de salida no es una carpeta: {output_dir}"
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        test_file = output_dir / ".image_optimizer_write_test"
        test_file.touch()
        test_file.unlink()
    except (OSError, PermissionError) as exc:
        return f"No se puede escribir en la carpeta de salida '{output_dir}': {exc}"
    return None


if __name__ == "__main__":
    sys.exit(main())
