from __future__ import annotations

from pathlib import Path

import pytest

from printproof.config import ConfigError, load_plan


def write_plan(path: Path, *, replacements: dict[str, str] | None = None) -> Path:
    content = """
[job]
title = "Example sleeve insert"
project = "Example Artist"
requirements_basis = "Fictional production brief; confirm every printer requirement directly."

[print_spec]
trim_width_mm = 120
trim_height_mm = 120
bleed_mm = 3
minimum_ppi = 300
allowed_formats = ["png", "JPEG"]
""".strip()
    for old, new in (replacements or {}).items():
        content = content.replace(old, new)
    path.write_text(content + "\n", encoding="utf-8")
    return path


def test_load_plan_normalises_declared_formats_and_calculates_canvas(tmp_path: Path) -> None:
    plan = load_plan(write_plan(tmp_path / "brief.toml"))

    assert plan.print_spec.allowed_formats == ("PNG", "JPEG")
    assert plan.print_spec.total_width_mm == pytest.approx(126)
    assert plan.print_spec.total_height_mm == pytest.approx(126)
    assert plan.print_spec.minimum_width_px == 1489
    assert plan.print_spec.minimum_height_px == 1489


@pytest.mark.parametrize(
    "replacements, expected",
    [
        ({"bleed_mm = 3": "bleed_mm = -1"}, "print_spec.bleed_mm"),
        ({"minimum_ppi = 300": "minimum_ppi = 0"}, "print_spec.minimum_ppi"),
        (
            {'allowed_formats = ["png", "JPEG"]': ('allowed_formats = ["PNG", "png"]')},
            "duplicates",
        ),
    ],
)
def test_load_plan_rejects_invalid_physical_brief(
    tmp_path: Path, replacements: dict[str, str], expected: str
) -> None:
    with pytest.raises(ConfigError, match=expected):
        load_plan(write_plan(tmp_path / "brief.toml", replacements=replacements))


def test_load_plan_rejects_unknown_fields_that_could_hide_a_misspelled_requirement(
    tmp_path: Path,
) -> None:
    brief = write_plan(tmp_path / "brief.toml")
    brief.write_text(brief.read_text(encoding="utf-8") + "minium_ppi = 300\n", encoding="utf-8")

    with pytest.raises(ConfigError, match="unknown field"):
        load_plan(brief)
