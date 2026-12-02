from pathlib import Path

from PIL import Image

from tools.benchmark_scalability import discover_images, dimensions, stage_inputs, validate_outputs


def test_discover_images_only_returns_valid_supported_files(tmp_path):
    Image.new("RGB", (32, 24), "red").save(tmp_path / "a.jpg")
    (tmp_path / "b.jpg").write_bytes(b"not an image")
    (tmp_path / "c.txt").write_text("ignore")

    found = discover_images(tmp_path)

    assert [p.name for p in found] == ["a.jpg"]


def test_dimensions_returns_source_dimensions(tmp_path):
    path = tmp_path / "sample.png"
    Image.new("RGB", (64, 48), "blue").save(path)

    assert dimensions(path) == (64, 48)


def test_stage_inputs_links_or_copies_without_modifying_source(tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "stage"
    source.mkdir()
    original = source / "photo.jpg"
    Image.new("RGB", (16, 16), "green").save(original)
    before = original.read_bytes()

    stage_inputs([original], target)

    assert (target / original.name).read_bytes() == before
    assert original.read_bytes() == before


def test_validate_outputs_checks_image_and_dimensions(tmp_path):
    output_dir = tmp_path / "out"
    output_dir.mkdir()
    Image.new("RGB", (40, 30), "black").save(output_dir / "ok.webp", format="WEBP")
    rows = [{
        "nombre_archivo": "ok.webp",
        "dimensiones_finales": "40x30",
        "estado_validacion": "ok",
        "estado": "ok",
    }]

    valid, errors, problems = validate_outputs(rows, output_dir)

    assert (valid, errors, problems) == (1, 0, [])


def test_validate_outputs_counts_dimension_mismatch(tmp_path):
    output_dir = tmp_path / "out"
    output_dir.mkdir()
    Image.new("RGB", (40, 30), "black").save(output_dir / "bad.webp", format="WEBP")
    rows = [{
        "nombre_archivo": "bad.webp",
        "dimensiones_finales": "30x40",
        "estado_validacion": "ok",
        "estado": "ok",
    }]

    valid, errors, problems = validate_outputs(rows, output_dir)

    assert valid == 0
    assert errors == 1
    assert "dimensiones" in problems[0]


def test_validate_outputs_treats_intentional_skip_as_non_error(tmp_path):
    valid, errors, problems = validate_outputs(
        [{"nombre_archivo": "skipped.jpg", "estado": "skipped"}], tmp_path
    )

    assert (valid, errors, problems) == (0, 0, [])
