"""Read-only image facts and declared physical-pixel-brief comparisons."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from printproof.config import PrintPlan


class ArtworkError(ValueError):
    """Raised when a supplied artwork path cannot be read as a supported image file."""


ASPECT_TOLERANCE_PERCENT = 0.1


@dataclass(frozen=True)
class ArtworkFact:
    """Observed readable image facts; none establishes print, rights, or creative suitability."""

    source_path: Path
    file_bytes: int
    sha256: str
    format: str
    mode: str
    width_px: int
    height_px: int
    embedded_dpi: tuple[float, float] | None

    @property
    def aspect_ratio(self) -> float:
        """Return the encoded pixel width-to-height ratio."""

        return self.width_px / self.height_px


@dataclass(frozen=True)
class Assessment:
    """Transparent match state against only the human-declared pixel brief."""

    status: str
    format_matches: bool
    canvas_aspect_matches: bool
    effective_ppi_matches: bool
    effective_ppi: float
    width_ppi: float
    height_ppi: float
    aspect_error_percent: float
    failed_checks: tuple[str, ...]


def sha256_file(path: Path) -> str:
    """Return the exact source-file fingerprint without retaining or changing the source."""

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def observed_dpi(value: object) -> tuple[float, float] | None:
    """Keep sane embedded DPI metadata only as a reported observation, never a pass condition."""

    if not isinstance(value, tuple) or len(value) != 2:
        return None
    first, second = value
    if isinstance(first, bool) or isinstance(second, bool):
        return None
    if not isinstance(first, (int, float)) or not isinstance(second, (int, float)):
        return None
    first_float, second_float = float(first), float(second)
    if first_float <= 0 or second_float <= 0:
        return None
    return first_float, second_float


def inspect_artwork(path: Path) -> ArtworkFact:
    """Read an image for encoded facts without modifying it or inferring print safety."""

    if not path.is_file():
        raise ArtworkError(f"artwork file does not exist or is not a regular file: {path}")
    try:
        with Image.open(path) as image:
            image.load()
            image_format = image.format
            width_px, height_px = image.size
            mode = image.mode
            embedded = observed_dpi(image.info.get("dpi"))
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as error:
        raise ArtworkError(f"artwork is not a readable image file: {path}") from error
    if not image_format or width_px <= 0 or height_px <= 0:
        raise ArtworkError(f"artwork is not a readable image with positive dimensions: {path}")
    stat = path.stat()
    return ArtworkFact(
        source_path=path,
        file_bytes=stat.st_size,
        sha256=sha256_file(path),
        format=image_format.upper(),
        mode=mode,
        width_px=width_px,
        height_px=height_px,
        embedded_dpi=embedded,
    )


def assess(plan: PrintPlan, artwork: ArtworkFact) -> Assessment:
    """Compare image pixels to the declared physical canvas without certifying print readiness."""

    spec = plan.print_spec
    width_ppi = (artwork.width_px / spec.total_width_mm) * 25.4
    height_ppi = (artwork.height_px / spec.total_height_mm) * 25.4
    effective_ppi = min(width_ppi, height_ppi)
    aspect_error_percent = abs((artwork.aspect_ratio / spec.required_aspect_ratio) - 1) * 100
    format_matches = artwork.format in spec.allowed_formats
    canvas_aspect_matches = aspect_error_percent <= ASPECT_TOLERANCE_PERCENT
    effective_ppi_matches = effective_ppi >= spec.minimum_ppi
    failures: list[str] = []
    if not format_matches:
        failures.append("format")
    if not canvas_aspect_matches:
        failures.append("canvas_aspect")
    if not effective_ppi_matches:
        failures.append("effective_ppi")
    status = "meets_declared_pixel_brief" if not failures else "does_not_meet_declared_pixel_brief"
    return Assessment(
        status=status,
        format_matches=format_matches,
        canvas_aspect_matches=canvas_aspect_matches,
        effective_ppi_matches=effective_ppi_matches,
        effective_ppi=effective_ppi,
        width_ppi=width_ppi,
        height_ppi=height_ppi,
        aspect_error_percent=aspect_error_percent,
        failed_checks=tuple(failures),
    )
