from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from printproof.config import load_plan
from printproof.service import ArtworkError, assess, inspect_artwork

from .test_config import write_plan


def make_png(path: Path, size: tuple[int, int], *, dpi: tuple[int, int] | None = None) -> Path:
    image = Image.new("RGB", size, color=(25, 24, 23))
    save_options: dict[str, object] = {}
    if dpi is not None:
        save_options["dpi"] = dpi
    image.save(path, format="PNG", **save_options)
    return path


def make_jpeg(path: Path, size: tuple[int, int]) -> Path:
    Image.new("RGB", size, color=(25, 24, 23)).save(path, format="JPEG")
    return path


def test_inspect_and_assess_matching_declared_pixel_brief(tmp_path: Path) -> None:
    plan = load_plan(write_plan(tmp_path / "brief.toml"))
    artwork = inspect_artwork(make_png(tmp_path / "cover.png", (1500, 1500)))
    assessment = assess(plan, artwork)

    assert artwork.format == "PNG"
    assert artwork.width_px == 1500
    assert assessment.status == "meets_declared_pixel_brief"
    assert assessment.format_matches is True
    assert assessment.canvas_aspect_matches is True
    assert assessment.effective_ppi == pytest.approx(302.381, rel=1e-3)
    assert assessment.effective_ppi_matches is True


def test_assessment_keeps_pixel_density_separate_from_embedded_dpi(tmp_path: Path) -> None:
    plan = load_plan(write_plan(tmp_path / "brief.toml"))
    artwork = inspect_artwork(make_png(tmp_path / "cover.png", (1400, 1400), dpi=(600, 600)))
    assessment = assess(plan, artwork)

    assert artwork.embedded_dpi == pytest.approx((600, 600), abs=0.1)
    assert assessment.effective_ppi < 300
    assert assessment.effective_ppi_matches is False
    assert assessment.status == "does_not_meet_declared_pixel_brief"


def test_assessment_flags_canvas_aspect_mismatch(tmp_path: Path) -> None:
    plan = load_plan(write_plan(tmp_path / "brief.toml"))
    artwork = inspect_artwork(make_png(tmp_path / "cover.png", (1500, 1400)))
    assessment = assess(plan, artwork)

    assert assessment.canvas_aspect_matches is False
    assert assessment.status == "does_not_meet_declared_pixel_brief"
    assert "canvas_aspect" in assessment.failed_checks


def test_assessment_flags_a_readable_format_outside_the_declared_brief(tmp_path: Path) -> None:
    plan = load_plan(
        write_plan(
            tmp_path / "brief.toml",
            replacements={'allowed_formats = ["png", "JPEG"]': 'allowed_formats = ["PNG"]'},
        )
    )
    artwork = inspect_artwork(make_jpeg(tmp_path / "cover.jpg", (1500, 1500)))
    assessment = assess(plan, artwork)

    assert artwork.format == "JPEG"
    assert assessment.format_matches is False
    assert assessment.failed_checks == ("format",)


def test_inspect_rejects_unreadable_file(tmp_path: Path) -> None:
    bad_file = tmp_path / "not-an-image.png"
    bad_file.write_text("not image data", encoding="utf-8")

    with pytest.raises(ArtworkError, match="readable image"):
        inspect_artwork(bad_file)
