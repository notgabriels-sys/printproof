"""Strict local parsing for declared physical-artwork pixel briefs."""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    """Raised when a local Printproof declaration cannot be safely interpreted."""


FORMAT_ALIASES = {"JPG": "JPEG", "TIF": "TIFF"}


@dataclass(frozen=True)
class Job:
    """Human-declared context for one physical-artwork pixel preflight."""

    title: str
    project: str
    requirements_basis: str


@dataclass(frozen=True)
class PrintSpec:
    """Declared physical canvas and pixel-density requirements, not printer evidence."""

    trim_width_mm: float
    trim_height_mm: float
    bleed_mm: float
    minimum_ppi: float
    allowed_formats: tuple[str, ...]

    @property
    def total_width_mm(self) -> float:
        """Return the declared trim width plus bleed on both sides."""

        return self.trim_width_mm + (2 * self.bleed_mm)

    @property
    def total_height_mm(self) -> float:
        """Return the declared trim height plus bleed on both sides."""

        return self.trim_height_mm + (2 * self.bleed_mm)

    @property
    def required_aspect_ratio(self) -> float:
        """Return the declared full-canvas width-to-height ratio."""

        return self.total_width_mm / self.total_height_mm

    @property
    def minimum_width_px(self) -> int:
        """Return the whole-pixel minimum required across the declared full width."""

        return math.ceil((self.total_width_mm / 25.4) * self.minimum_ppi)

    @property
    def minimum_height_px(self) -> int:
        """Return the whole-pixel minimum required across the declared full height."""

        return math.ceil((self.total_height_mm / 25.4) * self.minimum_ppi)


@dataclass(frozen=True)
class PrintPlan:
    """One fully parsed local brief used for a non-destructive image check."""

    job: Job
    print_spec: PrintSpec
    source_path: Path


def load_toml(path: Path) -> dict[str, Any]:
    """Load a TOML document and turn syntax and filesystem errors into useful input errors."""

    try:
        with path.open("rb") as handle:
            payload = tomllib.load(handle)
    except FileNotFoundError as error:
        raise ConfigError(f"brief file does not exist: {path}") from error
    except IsADirectoryError as error:
        raise ConfigError(f"brief path is a directory, not a TOML file: {path}") from error
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"invalid TOML in {path}: {error}") from error
    if not isinstance(payload, dict):
        raise ConfigError("brief root must be a TOML table")
    return payload


def require_table(payload: dict[str, Any], key: str) -> dict[str, Any]:
    """Return one required table with a clear path-qualified error."""

    value = payload.get(key)
    if not isinstance(value, dict):
        raise ConfigError(f"{key} must be a TOML table")
    return value


def reject_unknown_keys(payload: dict[str, Any], allowed: set[str], section: str) -> None:
    """Reject unrecognised keys so a misspelled physical requirement cannot pass silently."""

    unknown = sorted(set(payload) - allowed)
    if unknown:
        raise ConfigError(f"{section} contains unknown field(s): {', '.join(unknown)}")


def require_text(payload: dict[str, Any], key: str, section: str) -> str:
    """Return a nonblank text field without imposing a creative or production value."""

    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{section}.{key} must be nonblank text")
    return value.strip()


def require_number(
    payload: dict[str, Any], key: str, section: str, *, minimum: float, inclusive: bool
) -> float:
    """Return a finite numeric physical value with a declared lower bound."""

    value = payload.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{section}.{key} must be a number")
    number = float(value)
    if not math.isfinite(number):
        raise ConfigError(f"{section}.{key} must be finite")
    valid = number >= minimum if inclusive else number > minimum
    comparison = "at least" if inclusive else "greater than"
    if not valid:
        raise ConfigError(f"{section}.{key} must be {comparison} {minimum}")
    return number


def parse_formats(payload: dict[str, Any]) -> tuple[str, ...]:
    """Normalise the declared Pillow-format names used for an explicit brief check."""

    value = payload.get("allowed_formats")
    if not isinstance(value, list) or not value:
        raise ConfigError("print_spec.allowed_formats must be a nonempty array of format names")
    formats: list[str] = []
    for index, item in enumerate(value, start=1):
        if not isinstance(item, str) or not item.strip():
            raise ConfigError(f"print_spec.allowed_formats[{index}] must be nonblank text")
        normalized = FORMAT_ALIASES.get(item.strip().upper(), item.strip().upper())
        if not normalized.replace("-", "").isalnum():
            raise ConfigError(f"print_spec.allowed_formats[{index}] is not a safe format name")
        formats.append(normalized)
    if len(set(formats)) != len(formats):
        raise ConfigError("print_spec.allowed_formats contains duplicates after normalisation")
    return tuple(formats)


def load_plan(path: Path) -> PrintPlan:
    """Parse one minimal physical-artwork brief without reading, changing, or exporting artwork."""

    payload = load_toml(path)
    reject_unknown_keys(payload, {"job", "print_spec"}, "root")
    job_payload = require_table(payload, "job")
    spec_payload = require_table(payload, "print_spec")
    reject_unknown_keys(job_payload, {"title", "project", "requirements_basis"}, "job")
    reject_unknown_keys(
        spec_payload,
        {"trim_width_mm", "trim_height_mm", "bleed_mm", "minimum_ppi", "allowed_formats"},
        "print_spec",
    )
    job = Job(
        title=require_text(job_payload, "title", "job"),
        project=require_text(job_payload, "project", "job"),
        requirements_basis=require_text(job_payload, "requirements_basis", "job"),
    )
    print_spec = PrintSpec(
        trim_width_mm=require_number(
            spec_payload, "trim_width_mm", "print_spec", minimum=0, inclusive=False
        ),
        trim_height_mm=require_number(
            spec_payload, "trim_height_mm", "print_spec", minimum=0, inclusive=False
        ),
        bleed_mm=require_number(spec_payload, "bleed_mm", "print_spec", minimum=0, inclusive=True),
        minimum_ppi=require_number(
            spec_payload, "minimum_ppi", "print_spec", minimum=0, inclusive=False
        ),
        allowed_formats=parse_formats(spec_payload),
    )
    return PrintPlan(job=job, print_spec=print_spec, source_path=path)
