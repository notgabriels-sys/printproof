"""Local Printproof reports and portable generated-file manifests."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from printproof.config import PrintPlan
from printproof.service import ASPECT_TOLERANCE_PERCENT, ArtworkFact, Assessment


@dataclass(frozen=True)
class PreflightBundle:
    """Files written by one non-overwriting local print-pixel preflight build."""

    output_path: Path
    markdown_path: Path
    document_path: Path
    manifest_path: Path


def markdown_cell(value: object) -> str:
    """Keep user-declared fields inside predictable one-cell Markdown tables."""

    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def status_label(status: str) -> str:
    """Make the narrow comparison outcome legible without implying a print-ready verdict."""

    if status == "meets_declared_pixel_brief":
        return "MEETS DECLARED PIXEL BRIEF"
    return "DOES NOT MEET DECLARED PIXEL BRIEF"


def yes_no(value: bool) -> str:
    """Render explicit check results consistently."""

    return "yes" if value else "no"


def format_dpi(dpi: tuple[float, float] | None) -> str:
    """Render embedded metadata only as observed source metadata."""

    if dpi is None:
        return "Not present or not usable"
    return f"{dpi[0]:.3f} × {dpi[1]:.3f} (observed only)"


def render_markdown(plan: PrintPlan, artwork: ArtworkFact, assessment: Assessment) -> str:
    """Render measured source facts and transparent calculations without print certification."""

    spec = plan.print_spec
    failed = ", ".join(f"`{item}`" for item in assessment.failed_checks) or "None"
    lines = [
        f"# Print preflight — {plan.job.title}",
        "",
        f"**Project (declared):** {plan.job.project}  ",
        f"**Narrow outcome:** **{status_label(assessment.status)}**  ",
        "**This is not a print-ready certification.**",
        "",
        "## Declared physical brief",
        "",
        "| Field | Declared value |",
        "| --- | --- |",
        f"| Trim canvas | {spec.trim_width_mm:.3f} × {spec.trim_height_mm:.3f} mm |",
        f"| Bleed per edge | {spec.bleed_mm:.3f} mm |",
        (
            "| Full canvas used for calculation | "
            f"{spec.total_width_mm:.3f} × {spec.total_height_mm:.3f} mm |"
        ),
        f"| Minimum effective PPI | {spec.minimum_ppi:.3f} |",
        f"| Minimum pixel envelope | {spec.minimum_width_px} × {spec.minimum_height_px} px |",
        f"| Allowed source formats | {', '.join(f'`{item}`' for item in spec.allowed_formats)} |",
        "",
        "## Observed source image",
        "",
        "| Field | Observed value |",
        "| --- | --- |",
        f"| File | `{markdown_cell(artwork.source_path.name)}` |",
        f"| SHA-256 | `{artwork.sha256}` |",
        f"| Bytes | {artwork.file_bytes} |",
        f"| Readable format | `{artwork.format}` |",
        f"| Image mode | `{markdown_cell(artwork.mode)}` (reported, not validated) |",
        f"| Encoded pixels | {artwork.width_px} × {artwork.height_px} px |",
        f"| Embedded DPI metadata | {format_dpi(artwork.embedded_dpi)} |",
        "",
        "## Pixel comparison",
        "",
        "| Check | Calculation / result | Match |",
        "| --- | --- | --- |",
        (
            "| Declared format | "
            f"`{artwork.format}` in declared format list | "
            f"{yes_no(assessment.format_matches)} |"
        ),
        (
            "| Full-canvas aspect | "
            f"{assessment.aspect_error_percent:.4f}% difference; "
            f"tool tolerance ≤ {ASPECT_TOLERANCE_PERCENT:.3f}% | "
            f"{yes_no(assessment.canvas_aspect_matches)} |"
        ),
        (
            "| Effective PPI | "
            f"width {assessment.width_ppi:.3f}; height {assessment.height_ppi:.3f}; "
            f"effective minimum {assessment.effective_ppi:.3f} | "
            f"{yes_no(assessment.effective_ppi_matches)} |"
        ),
        f"| Failed declared checks | {failed} | — |",
        "",
        "## Declaration basis",
        "",
        plan.job.requirements_basis,
        "",
        "## Scope boundary",
        "",
        (
            "Printproof measures readable encoded pixels and compares them to this declared "
            "physical canvas and minimum-PPI brief. It does not certify print readiness and "
            "does not validate colour profile or CMYK conversion, ICC data, colour mode, bit "
            "depth, bleed content, trim/crop marks, safe area, ink coverage, transparency "
            "flattening, font embedding, artwork rights, printer template, printer acceptance, "
            "substrate, finish, proof, shipment, or final print quality. Embedded DPI metadata "
            "is reported only; the effective PPI above is calculated from encoded pixels and "
            "declared physical dimensions. Confirm the current printer's written specification "
            "directly before production."
        ),
        "",
    ]
    return "\n".join(lines)


def preflight_document(
    plan: PrintPlan, artwork: ArtworkFact, assessment: Assessment
) -> dict[str, object]:
    """Return a structured local record of declared requirements and observed image facts."""

    spec = plan.print_spec
    return {
        "schema_version": 1,
        "status": assessment.status,
        "job": {
            "title": plan.job.title,
            "project": plan.job.project,
            "requirements_basis": plan.job.requirements_basis,
        },
        "declared_print_spec": {
            "trim_width_mm": spec.trim_width_mm,
            "trim_height_mm": spec.trim_height_mm,
            "bleed_mm": spec.bleed_mm,
            "full_width_mm": spec.total_width_mm,
            "full_height_mm": spec.total_height_mm,
            "minimum_ppi": spec.minimum_ppi,
            "minimum_width_px": spec.minimum_width_px,
            "minimum_height_px": spec.minimum_height_px,
            "allowed_formats": list(spec.allowed_formats),
            "aspect_tolerance_percent": ASPECT_TOLERANCE_PERCENT,
        },
        "observed_artwork": {
            "file_name": artwork.source_path.name,
            "bytes": artwork.file_bytes,
            "sha256": artwork.sha256,
            "format": artwork.format,
            "mode": artwork.mode,
            "width_px": artwork.width_px,
            "height_px": artwork.height_px,
            "embedded_dpi": list(artwork.embedded_dpi) if artwork.embedded_dpi else None,
        },
        "comparison": {
            "format_matches": assessment.format_matches,
            "canvas_aspect_matches": assessment.canvas_aspect_matches,
            "effective_ppi_matches": assessment.effective_ppi_matches,
            "width_ppi": assessment.width_ppi,
            "height_ppi": assessment.height_ppi,
            "effective_ppi": assessment.effective_ppi,
            "aspect_error_percent": assessment.aspect_error_percent,
            "failed_checks": list(assessment.failed_checks),
        },
        "scope_boundary": (
            "This is a declared physical-pixel brief comparison, not a print-ready "
            "certification. It does not validate colour, profile, printer, legal, content, "
            "proof, or output quality."
        ),
    }


def sha256(path: Path) -> str:
    """Return a generated-file digest for the portable local output manifest."""

    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_bundle(
    plan: PrintPlan, artwork: ArtworkFact, assessment: Assessment, output_path: Path
) -> PreflightBundle:
    """Write a new local evidence packet without changing source artwork or overwriting it."""

    if output_path.exists():
        raise FileExistsError(f"output directory already exists: {output_path}")
    output_path.mkdir(parents=True)
    markdown_path = output_path / "PRINT_PREFLIGHT.md"
    document_path = output_path / "print-preflight.json"
    manifest_path = output_path / "manifest.json"
    markdown_path.write_text(render_markdown(plan, artwork, assessment), encoding="utf-8")
    document_path.write_text(
        json.dumps(preflight_document(plan, artwork, assessment), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    generated_files = (markdown_path, document_path)
    manifest_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "status": assessment.status,
                "source_artwork": {
                    "file_name": artwork.source_path.name,
                    "bytes": artwork.file_bytes,
                    "sha256": artwork.sha256,
                },
                "generated_files": [
                    {"path": path.name, "bytes": path.stat().st_size, "sha256": sha256(path)}
                    for path in generated_files
                ],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    return PreflightBundle(
        output_path=output_path,
        markdown_path=markdown_path,
        document_path=document_path,
        manifest_path=manifest_path,
    )
