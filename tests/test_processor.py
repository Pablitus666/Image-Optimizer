"""Pruebas del procesador por lotes y de unidad."""

from __future__ import annotations

from PIL import Image

from image_optimizer.core.processor import Processor
from image_optimizer.profiles.profile import Variant


def test_procesamiento_por_lotes(processor, tmp_images, output_dir, all_profiles):
    """Procesa varias imágenes con un perfil y verifica que se generan WebP."""
    entrada, datos = tmp_images
    perfil = all_profiles["gallery-extra"]
    resultados = []
    for ruta in datos.values():
        resultados.extend(processor.process(ruta, output_dir, perfil))

    generados = [r for r in resultados if r.status == "ok"]
    assert len(generados) == len(datos)
    for r in generados:
        assert r.output_path is not None
        assert r.output_path.suffix == ".webp"
        assert r.validation_ok is True
        assert r.final_size > 0


def test_nombres_con_espacios_y_acentos(processor, tmp_images, output_dir, all_profiles):
    """Archivos con espacios y acentos se procesan sin error."""
    entrada, datos = tmp_images
    perfil = all_profiles["gallery-extra"]
    resultados = processor.process(datos["accented"], output_dir, perfil)
    assert resultados[0].status == "ok"
    assert resultados[0].output_path is not None


def test_no_ampliar_imagen_pequena_en_procesador(processor, tmp_images, output_dir, all_profiles):
    """Una imagen pequeña no se amplía durante el procesamiento."""
    entrada, datos = tmp_images
    # Perfil custom con límite muy grande
    perfil = all_profiles["custom"]
    resultados = processor.process(datos["small"], output_dir, perfil)
    r = resultados[0]
    assert r.status == "ok"
    assert r.final_width <= 200
    assert r.final_height <= 150


def test_orientacion_exif_en_procesador(processor, tmp_images, output_dir, all_profiles):
    """La imagen con EXIF se rota y conserva dimensiones coherentes."""
    entrada, datos = tmp_images
    perfil = all_profiles["gallery-extra"]
    resultados = processor.process(datos["exif"], output_dir, perfil)
    r = resultados[0]
    assert r.status == "ok"
    # 800x600 con orientación 6 -> tras rotar, ancho<=alto
    assert r.final_width <= r.final_height


def test_validacion_de_archivo_generado(processor, tmp_images, output_dir, all_profiles):
    """El archivo generado supera la validación (es un WebP válido)."""
    entrada, datos = tmp_images
    perfil = all_profiles["gallery-extra"]
    resultados = processor.process(datos["big"], output_dir, perfil)
    r = resultados[0]
    assert r.validation_ok is True
    from PIL import Image as _Image

    with _Image.open(r.output_path) as im:
        im.load()
        assert im.format == "WEBP"


def test_archivo_entrada_inexistente(processor, tmp_path, all_profiles):
    """Manejo de error: archivo de entrada que no existe."""
    perfil = all_profiles["gallery-extra"]
    resultados = processor.process(tmp_path / "no_existe.jpg", tmp_path / "salida", perfil)
    assert len(resultados) == 1
    assert resultados[0].status == "error"
    assert resultados[0].validation_ok is False
    assert resultados[0].error_message is not None


def test_extension_no_soportada(processor, tmp_path, output_dir, all_profiles):
    """Manejo de error: extensión de archivo no soportada."""
    perfil = all_profiles["gallery-extra"]
    archivo_raro = tmp_path / "documento.txt"
    archivo_raro.write_text("no soy una imagen")
    resultados = processor.process(archivo_raro, output_dir, perfil)
    assert resultados[0].status == "error"


def test_webp_entrada_se_procesa(processor, tmp_images, output_dir, all_profiles):
    """Un WebP de entrada se convierte a WebP de salida correctamente."""
    entrada, datos = tmp_images
    perfil = all_profiles["gallery-extra"]
    resultados = processor.process(datos["webp_in"], output_dir, perfil)
    assert resultados[0].status == "ok"
    assert resultados[0].validation_ok is True


def test_calidad_predeterminada_80(processor, tmp_images, output_dir, all_profiles):
    """Calidad por defecto 80 cuando no se especifica."""
    entrada, datos = tmp_images
    perfil = all_profiles["gallery-extra"]
    assert perfil.variants()[0].quality == 80
