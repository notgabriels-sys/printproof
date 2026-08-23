# Printproof

Printproof is a local, read-only preflight for one supplied artwork image against a **human-declared** physical trim, bleed, minimum-PPI, and allowed-format brief. It is intended for the point just before an artwork file is handed to a printer, packaging manufacturer, or production contact.

It measures encoded image pixels, calculates the effective PPI from the declared full physical canvas, checks the full-canvas aspect ratio with a documented `0.1%` tolerance, and records the supplied file's format, mode, size, embedded DPI metadata, byte count, and SHA-256 fingerprint.

Passing means only: **the readable supplied file meets this declared pixel brief.** It is not a print-ready verdict.

## What it checks

- Required declared job context and a statement of the source of the production brief.
- Positive trim width/height, non-negative bleed, positive minimum PPI, and one or more declared allowed formats.
- A readable image supported by Pillow; the source file is never changed, exported, copied, uploaded, or shared.
- The observed format against the brief's allowed format list.
- Encoded pixel aspect ratio against the declared full canvas (trim plus bleed), using a fixed, disclosed `0.1%` tool tolerance.
- Width/height PPI from encoded pixels and the declared full physical size. The lower axis is reported as the effective PPI.
- A non-overwriting local evidence packet with generated-file hashes.

## What it does not establish

Printproof does **not** certify print readiness. It does not validate colour profile or CMYK conversion, ICC data, colour mode, bit depth, bleed content, trim/crop marks, safe area, ink coverage, transparency flattening, font embedding, artwork rights, a printer template, printer acceptance, substrate, finish, proof, shipment, or final print quality.

Embedded DPI metadata is shown only as an observation. The pass/fail calculation uses the image's encoded pixels and the physical dimensions you declared, not its embedded DPI metadata.

Every actual printer, product, stock, and template has its own current requirements. Put the exact written source in `job.requirements_basis` and confirm it directly before production.

## Install

Requires Python 3.11 or later.

```sh
uv tool install .
```

For development:

```sh
uv venv .venv
uv pip install --python .venv/bin/python -e '.[dev]'
```

## Use

Start from the fictional example and replace every value with the current written brief for the physical product.

```sh
printproof check examples/physical-artwork-example.toml ./artwork/sleeve-front.png
printproof check examples/physical-artwork-example.toml ./artwork/sleeve-front.png --json
printproof build examples/physical-artwork-example.toml ./artwork/sleeve-front.png --output ./delivery/print-preflight
```

`check` never writes files. Its exit status is:

- `0` — readable artwork meets the declared pixel/format/aspect brief.
- `2` — readable artwork does not meet one or more declared checks. Review the report; this is not an automated correction.
- `1` — invalid brief, unreadable/missing artwork, or an output-directory error.

`build` writes an evidence packet for either a matching or non-matching readable artwork, then uses the same `0`/`2` result. It refuses to replace an existing output directory.

```text
print-preflight/
├── PRINT_PREFLIGHT.md
├── print-preflight.json
└── manifest.json
```

The source artwork remains untouched. `manifest.json` fingerprints it by basename, byte count, and SHA-256; it does not copy it into the packet.

## Brief format

```toml
[job]
title = "Example square sleeve insert"
project = "Example Artist"
requirements_basis = "Fictional production brief; confirm actual printer requirements directly."

[print_spec]
trim_width_mm = 120
trim_height_mm = 120
bleed_mm = 3
minimum_ppi = 300
allowed_formats = ["PNG", "JPEG", "TIFF"]
```

`JPG` normalises to `JPEG`; `TIF` normalises to `TIFF`. The allowed formats are your declaration, not Printproof's recommendation or a statement of what a printer accepts.

## Development

```sh
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
```

The only runtime dependency is [Pillow](https://python-pillow.org/) for readable local image metadata. Printproof makes no network requests and includes no external upload, browser, shell-command, or destructive-file operation.

---

---

<!-- funnel-footer -->
Part of the Gabriel Tools + Code catalog — [browse all tools, products, repositories, and services](https://gabriel-tools-and-code.notgabriels960914.chatgpt.site/).

Free and open source: [theme-contrast](https://github.com/notgabriels-sys/theme-contrast) (WCAG contrast checking for colour themes) · [htmlshot](https://github.com/notgabriels-sys/htmlshot) (HTML → exact-size PNG/PDF) · [50 dark themes for Claude Code](https://github.com/notgabriels-sys/claude-code-50-dark-themes).

Hologram People soundware and Gabriel audio/product work are linked from the master catalog above.

Mixing and mastering enquiries — [public preview](https://gabriel-mixing-and-mastering-d1dmyt.v2.appdeploy.ai/).
