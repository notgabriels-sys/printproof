"""Command-line interface for read-only local Printproof checks and evidence packets."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from printproof.config import ConfigError, PrintPlan, load_plan
from printproof.report import preflight_document, status_label, write_bundle
from printproof.service import ArtworkError, ArtworkFact, Assessment, assess, inspect_artwork


def build_parser() -> argparse.ArgumentParser:
    """Build the intentionally small two-command interface."""

    parser = argparse.ArgumentParser(
        prog="printproof",
        description=(
            "Compare supplied artwork pixels to a declared physical trim, bleed, and PPI brief."
        ),
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    for command in ("check", "build"):
        subparser = subcommands.add_parser(command)
        subparser.add_argument("brief", type=Path, help="TOML physical-production brief")
        subparser.add_argument("artwork", type=Path, help="Readable local artwork image")
        subparser.add_argument(
            "--json", action="store_true", help="Print machine-readable result JSON"
        )
        if command == "build":
            subparser.add_argument(
                "--output", required=True, type=Path, help="New output directory"
            )
    return parser


def concise_text(plan: PrintPlan, artwork: ArtworkFact, assessment: Assessment) -> str:
    """Render a no-claim terminal summary for a human local review."""

    lines = [
        f"Print preflight: {plan.job.title}",
        f"Narrow outcome: {status_label(assessment.status)}",
        f"Observed image: {artwork.format} {artwork.width_px} × {artwork.height_px} px",
        (
            f"Declared full canvas: {plan.print_spec.total_width_mm:.3f} × "
            f"{plan.print_spec.total_height_mm:.3f} mm at minimum "
            f"{plan.print_spec.minimum_ppi:.3f} PPI"
        ),
        f"Calculated effective PPI: {assessment.effective_ppi:.3f}",
        f"Failed declared checks: {', '.join(assessment.failed_checks) or 'None'}",
        (
            "Printproof does not certify print readiness or validate colour profile, "
            "bleed content, "
            "printer acceptance, rights, or final print quality."
        ),
    ]
    return "\n".join(lines)


def run(brief_path: Path, artwork_path: Path) -> tuple[PrintPlan, ArtworkFact, Assessment]:
    """Load local inputs and calculate the narrow declared-brief comparison."""

    plan = load_plan(brief_path)
    artwork = inspect_artwork(artwork_path)
    return plan, artwork, assess(plan, artwork)


def main(argv: Sequence[str] | None = None) -> int:
    """Run Printproof and return portable shell statuses without raising user-input tracebacks."""

    args = build_parser().parse_args(argv)
    try:
        plan, artwork, assessment = run(args.brief, args.artwork)
        if args.command == "build":
            bundle = write_bundle(plan, artwork, assessment, args.output)
            document = preflight_document(plan, artwork, assessment)
            document["output_directory"] = str(bundle.output_path)
            if args.json:
                print(json.dumps(document, indent=2, sort_keys=True))
            else:
                print(f"Wrote local print preflight: {bundle.output_path}")
                print(concise_text(plan, artwork, assessment))
        elif args.json:
            document = preflight_document(plan, artwork, assessment)
            print(json.dumps(document, indent=2, sort_keys=True))
        else:
            print(concise_text(plan, artwork, assessment))
        return 0 if assessment.status == "meets_declared_pixel_brief" else 2
    except (ConfigError, ArtworkError, FileExistsError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
