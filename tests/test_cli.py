from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image

from printproof.cli import main

from .test_config import write_plan


def make_png(path: Path, size: tuple[int, int]) -> Path:
    Image.new("RGB", size, color=(25, 24, 23)).save(path, format="PNG")
    return path


def test_cli_check_returns_status_and_explicit_scope_boundary(tmp_path: Path, capsys) -> None:
    brief = write_plan(tmp_path / "brief.toml")
    artwork = make_png(tmp_path / "cover.png", (1500, 1500))

    assert main(["check", str(brief), str(artwork)]) == 0
    output = capsys.readouterr().out
    assert "MEETS DECLARED PIXEL BRIEF" in output
    assert "does not certify print readiness" in output


def test_cli_check_returns_two_when_pixel_brief_does_not_match(tmp_path: Path) -> None:
    brief = write_plan(tmp_path / "brief.toml")
    artwork = make_png(tmp_path / "cover.png", (1400, 1400))

    assert main(["check", str(brief), str(artwork), "--json"]) == 2


def test_cli_build_writes_evidence_even_when_brief_does_not_match(tmp_path: Path) -> None:
    brief = write_plan(tmp_path / "brief.toml")
    artwork = make_png(tmp_path / "cover.png", (1400, 1400))
    output = tmp_path / "preflight"

    assert main(["build", str(brief), str(artwork), "--output", str(output)]) == 2
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "does_not_meet_declared_pixel_brief"
    for entry in manifest["generated_files"]:
        contents = (output / entry["path"]).read_bytes()
        assert len(contents) == entry["bytes"]
        assert hashlib.sha256(contents).hexdigest() == entry["sha256"]
    assert "does not validate colour profile" in (output / "PRINT_PREFLIGHT.md").read_text(
        encoding="utf-8"
    )


def test_cli_build_refuses_overwrite_and_missing_artwork_is_an_error(tmp_path: Path) -> None:
    brief = write_plan(tmp_path / "brief.toml")
    artwork = make_png(tmp_path / "cover.png", (1500, 1500))
    output = tmp_path / "preflight"

    assert main(["build", str(brief), str(artwork), "--output", str(output)]) == 0
    assert main(["build", str(brief), str(artwork), "--output", str(output)]) == 1
    assert main(["check", str(brief), str(tmp_path / "missing.png")]) == 1
