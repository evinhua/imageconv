# Prompts

Reusable AI prompts for developing imgconv. Reference the specs for full context.

## Implement Phase 1: Core Conversion

```
Implement the core image conversion functionality for imgconv.

Context:
- See specs/mission.md for project goals and principles
- See specs/roadmap.md Phase 1 for full feature list
- See specs/tech-stack.md for libraries and project structure

Architecture:
- src/imgconv/cli.py: Click-based CLI with a `convert` command
- src/imgconv/converter.py: Conversion logic using Pillow
- src/imgconv/utils.py: File discovery, glob expansion, path helpers

CLI Interface:
  imgconv convert <input> --format <fmt> [--output <path>] [--quality <1-100>]
  imgconv convert "*.png" --format jpeg --output ./converted/

Requirements:
- Use Click for CLI with --help auto-generation
- Support input as single file path or glob pattern (e.g., "*.png", "images/**/*.bmp")
- Expand globs explicitly with `glob.glob(pattern, recursive=True)` — do not rely on shell expansion (Windows does not expand globs)
- Support output formats: PNG, JPEG, WebP, BMP, TIFF, GIF
- Normalize format aliases: accept `jpg`/`jpeg`/`JPEG`/`Jpeg` as equivalent; canonicalize before dispatch
- If --output is a directory, place converted files there with new extension
- If --output is omitted, save alongside original with new extension
- Never overwrite existing files without --force flag
- Write atomically: save to `<target>.tmp` in the destination directory, then `os.replace()` on success; remove the temp file on any failure
- Always call `ImageOps.exif_transpose()` on the loaded image before any further processing
- When saving to a format that does not support alpha (JPEG, BMP), composite onto an opaque background (default white; expose `--background COLOR`)
- Catch `PIL.Image.DecompressionBombError` per file as a recoverable error; do not raise `Image.MAX_IMAGE_PIXELS`
- Use save-time defaults: JPEG `optimize=True, progressive=True`; PNG `optimize=True`; WebP `method=6`
- Preserve ICC color profiles by default: read `img.info.get("icc_profile")` on open and pass to `Image.save(..., icc_profile=...)` for formats that support it (JPEG, PNG, WebP, TIFF). Do not drop it silently.
- Metadata is per-channel, not one blob. Support independent flags: `--strip-exif`, `--strip-xmp`, `--strip-iptc`, `--strip-profile` (ICC). Convenience: `--strip-metadata` strips EXIF+XMP+IPTC but keeps ICC; `--strip-all` strips everything; `--keep-metadata` preserves everything the target supports.
- Preserve metadata by copying opaque bytes from `img.info` (`exif`, `xmp`, `icc_profile`) straight to `Image.save()`. Never parse or transform user metadata fields.
- When target format does not support a metadata channel (e.g., EXIF in GIF), drop silently and emit a `-v` log line — do not fail.
- Defer heavy imports in cli.py so `imgconv --help` stays snappy
- Emit logs to stderr, results/summary to stdout; support `-v/--verbose` and `-q/--quiet`
- Add a `--version` flag on the root command
- Print summary: "Converted 5/5 files to JPEG"
- Exit-code policy: 0 = all succeeded, 1 = partial failure, 2 = usage error or total failure
- Handle errors per-file (don't abort batch on single failure); report each failure with the offending path
- Include type hints and docstrings on all public functions
```

## Implement Phase 2: Resize & Transform

```
Implement resize and transform operations for imgconv.

Context:
- See specs/roadmap.md Phase 2 for full feature list
- See specs/tech-stack.md for project structure
- Depends on Phase 1 I/O pipeline being complete

Architecture:
- src/imgconv/transform.py: All geometric operations
- Integrate as options on the `convert` command or as a separate `transform` subcommand

CLI Interface:
  imgconv convert input.png --format jpeg --resize 800x600
  imgconv convert input.png --format png --resize 50%
  imgconv convert input.png --format png --crop 0,0,200,200
  imgconv convert input.png --format png --rotate 90
  imgconv convert input.png --format png --flip horizontal

Requirements:
- Resize by exact dimensions: --resize WxH (e.g., 800x600)
- Resize by percentage: --resize 50%
- Implement `--resize` as a custom Click `ParamType` that parses both `WxH` and `N%` forms and raises a clear error on malformed input
- Resize preserving aspect ratio by default; --no-aspect-ratio to disable
- When shrinking with aspect ratio preserved, prefer `Image.thumbnail()` (in-place, faster); use `Image.resize()` when upscaling or when aspect ratio is disabled
- Crop with --crop X,Y,W,H (origin top-left); validate box lies within image bounds and raise a clear error otherwise
- Rotate with --rotate DEGREES (support 90, 180, 270, and arbitrary angles); use `expand=True` so output isn't clipped; use `Image.transpose()` for the cardinal angles (lossless, no resampling)
- Flip with --flip horizontal|vertical
- **Operations apply in the order specified on the command line.** Click does not preserve flag order natively — collect operations into an ordered list via per-option callbacks that append `(op_name, value)` tuples to a context list, then execute them in order. Do not rely on the order of function arguments.
- Multiple transforms can be chained: --resize 800x600 --rotate 90
- Chain transforms on a single in-memory `Image` — never re-open between stages
- Use LANCZOS resampling for resize by default
- Validate dimensions are positive integers; percentages are positive numbers; rotation degrees are finite floats
- Include type hints and docstrings
```

## Implement Phase 3: Image Editing

```
Implement image editing and adjustment operations for imgconv.

Context:
- See specs/roadmap.md Phase 3 for full feature list
- See specs/tech-stack.md for project structure
- Depends on Phase 1 I/O pipeline being complete

Architecture:
- src/imgconv/edit.py: All color/filter operations
- Use Pillow's ImageEnhance and ImageFilter modules

CLI Interface:
  imgconv convert input.png --format png --brightness 1.5
  imgconv convert input.png --format jpeg --contrast 0.8 --saturation 1.2
  imgconv convert input.png --format png --sharpen
  imgconv convert input.png --format png --blur 2.0
  imgconv convert input.png --format png --grayscale
  imgconv convert input.png --format jpeg --quality 85

Requirements:
- Brightness: --brightness FACTOR (1.0 = unchanged, >1 brighter, <1 darker)
- Contrast: --contrast FACTOR (1.0 = unchanged)
- Saturation: --saturation FACTOR (1.0 = unchanged, 0 = grayscale)
- Sharpen: --sharpen (apply UnsharpMask with sensible defaults)
- Blur: --blur RADIUS (Gaussian blur with given radius)
- Grayscale: --grayscale (convert to luminance via `ImageOps.grayscale()` or mode `"L"`)
- Quality: --quality 1-100 (JPEG/WebP compression level)
- **Edits apply in the order specified on the command line.** Use the same ordered-operation collector introduced in Phase 2 — append `(op_name, value)` tuples via Click callbacks and execute in order. Transform and edit ops share one ordered list so `--resize 800x600 --brightness 1.2 --rotate 90` runs in exact command-line order.
- Operate on a single in-memory `Image` object for the whole pipeline; no re-opening, no intermediate writes
- Grayscale before a colorized save format is fine; convert back to `"RGB"` before saving to JPEG
- Use ImageEnhance.Brightness, ImageEnhance.Contrast, ImageEnhance.Color
- Use ImageFilter.GaussianBlur, ImageFilter.UnsharpMask
- Validate factor values are non-negative finite floats (brightness/contrast/saturation may be 0; blur radius must be > 0)
- Include type hints and docstrings
```

## Implement Phase 4: Advanced Formats

```
Add advanced format support and power-user features to imgconv.

Context:
- See specs/roadmap.md Phase 4 for full feature list
- See specs/tech-stack.md for libraries (pillow-heif, pillow-avif-plugin, CairoSVG)
- See specs/tech-stack.md "Format plugin registry" for the architecture pattern

Requirements:
- HEIC/HEIF: Use pillow-heif to register HEIF opener with Pillow
- AVIF: Use pillow-avif-plugin for AVIF read/write
- SVG: Use CairoSVG to rasterize SVG. Default output size from viewBox/width/height at 96 DPI. `--dpi N` overrides. If SVG has no intrinsic dimensions, default to 1024×1024 and warn.
- ICO: Generate multi-size ICO files (16, 32, 48, 64, 128, 256)
- Metadata is implemented in Phase 1 with per-channel flags (`--strip-exif`, `--strip-xmp`, `--strip-iptc`, `--strip-profile`, plus `--strip-metadata` / `--strip-all` / `--keep-metadata` convenience flags). Phase 4 only extends: when writing HEIC/AVIF/SVG outputs, ensure ICC and EXIF bytes pass through via `Image.save()`'s format-specific kwargs. Never parse metadata — always pass-through as opaque bytes.
- **Color profile conversion** — `--convert-profile {sRGB,display-p3,...}` converts pixel data into the target profile via `ImageCms.buildTransformFromOpenProfiles` before saving, then embeds the target profile. Useful when converting CMYK JPEGs or wide-gamut captures to sRGB PNG/WebP. If source is CMYK and target is RGB-only, convert via embedded CMYK profile when present; fall back to `convert("RGB")` with a `-v` warning otherwise.

Multi-frame images (GIF, animated WebP, APNG, multi-page TIFF):
- `--frames first|all|N` flag:
  - `first` (default): process frame 0 only. Matches existing Phase 1 behavior.
  - `all`: iterate with `ImageSequence.Iterator(img)`; apply the pipeline to each frame; when the output format supports animation (GIF, WebP, APNG, multi-page TIFF), write a single animated file via `save(..., save_all=True, append_images=[...])` preserving `duration`, `loop`, and `disposal`. When it doesn't (JPEG, BMP, ICO), write one file per frame named `{stem}_{frame:04d}.{ext}`.
  - `N` (integer): process that frame only; error with exit code 2 if `N >= img.n_frames`.
- `--fps N` and `--loop N` override source animation timing / loop count.
- When a multi-frame source is written to a single-frame format without `--frames` set, emit a warning naming the dropped frame count.

Format plugin registry (src/imgconv/formats.py):
- Implement a centralized `FORMAT_PLUGINS` dict mapping format names to (module_name, install_hint) tuples
- Single `ensure_format(fmt)` function handles lazy import, Pillow registration, and user-facing error with install hint
- `imgconv --help` must not trigger any plugin imports
- Catch `ImportError` inside `ensure_format()` and surface the install hint as a user-facing error with exit code 2

Parallel processing:
- Default to `concurrent.futures.ThreadPoolExecutor` (Pillow releases the GIL around decode/encode)
- Default workers: `min(os.cpu_count(), 8, len(files))` — avoids over-subscription for I/O-bound work
- Offer `--parallel process` to opt in to `ProcessPoolExecutor` for heavy filter chains
- Note: macOS/Windows use the `spawn` start method, so any function submitted to a process pool must be a top-level, picklable module function (no lambdas, no closures)
- Expose `--workers N` to override the default

Progress: Use tqdm for progress bar on batch operations (--no-progress to disable); render to stderr so stdout stays machine-readable

Dry-run: --dry-run to print what would happen without writing files (must not create temp files either)

Inspect subcommand:
- `imgconv inspect <file>` prints: dimensions, format, color mode, file size, EXIF summary (camera, date, orientation)
- Output as human-readable text by default, `--json` for machine-readable
- Supports multiple files and glob patterns

Stdin/stdout:
- Accept `-` as input to read image data from stdin (single image only)
- Accept `-` as output (or `--output -`) to write result to stdout
- Suppress progress bars and summary when writing to stdout
- Detect input format from magic bytes when reading from stdin

Format inference:
- When output path has an extension, infer target format from it (e.g., `imgconv convert photo.png out.jpg` → JPEG)
- Explicit `--format` takes precedence over extension inference

SVG vectorization (raster → SVG):
- `--trace polygon|spline|pixel` enables vectorization via vtracer when output format is SVG
- Without `--trace`, raster images are embedded as base64 PNG inside an SVG wrapper
- Trace mode presets (tuned vtracer parameters):
  - `polygon`: mode=polygon, corner_threshold=90, splice_threshold=90, filter_speckle=2, color_precision=8, length_threshold=2.0, path_precision=5. Best for geometric shapes, logos, UI.
  - `spline`: mode=spline, corner_threshold=60, splice_threshold=45, filter_speckle=4, color_precision=6, length_threshold=4.0, path_precision=3. Best for photos, organic shapes.
  - `pixel`: mode=polygon, corner_threshold=90, splice_threshold=90, filter_speckle=0, color_precision=8, length_threshold=0.0, path_precision=8. Pixel-perfect, best for pixel art.
- Pipeline integration: transforms/edits apply before tracing (resize first, then vectorize)
- vtracer accepts PNG-encoded bytes via `convert_raw_image_to_svg(buf, img_format="png", ...)`
- Lazy import: only import vtracer when `--trace` is used; surface install hint on ImportError

Handle optional dependencies gracefully:
- If pillow-heif not installed and user requests HEIC, print:
  "HEIC support requires pillow-heif. Install with: pip install imgconv[heic]"
- Same pattern for AVIF and SVG/vtracer dependencies

Include type hints, docstrings, and tests for each new format.
```

## Write Tests

```
Write pytest tests for [MODULE] in the imgconv project.

Context:
- See specs/tech-stack.md for test tooling (pytest, ruff)
- Tests go in tests/ directory, mirroring src/imgconv/ structure

Test Setup:
- Create a conftest.py with fixtures for test images (small 10x10 PNGs, JPEGs)
- Use tmp_path fixture for output directories
- Use parametrize for format matrix testing

Test Categories:
1. Unit tests: Individual functions in converter.py, transform.py, edit.py
2. Integration tests: Full CLI invocations using Click's CliRunner
3. Edge cases: Corrupt files, unsupported formats, permission errors, zero-byte files

Requirements:
- Test every supported format conversion pair (PNG→JPEG, JPEG→WebP, etc.)
- Test batch processing with multiple files
- Test --force overwrite behavior
- Test error messages are user-friendly
- Test exit codes (0 success, 1 failure)
- Use pytest.mark.parametrize for format combinations
- Keep tests fast: use tiny images, mock slow operations if needed
- Aim for >90% coverage on core modules
```

## Code Review

```
Review this code for the imgconv project against project standards.

Check against specs/mission.md principles:
- Simplicity: Are common tasks achievable in one command?
- Composability: Can operations be chained without friction?
- Speed: Any unnecessary I/O, redundant processing, or blocking calls?
- Predictability: Are file overwrites protected? Is output clear?

Check against specs/tech-stack.md conventions:
- Using Click decorators correctly (not raw argparse)
- Using Pillow APIs (not shelling out to ImageMagick)
- Following src/imgconv/ module structure
- pyproject.toml for all config (no setup.py, setup.cfg)

Code quality:
- Type hints on all function signatures
- Docstrings on all public functions (PEP 257)
- Specific exception types (not bare except)
- Informative error messages that tell the user what to do
- No hardcoded paths or magic numbers
- Functions are focused and single-purpose
- Consistent naming (snake_case functions, UPPER_CASE constants)

Security:
- No path traversal vulnerabilities in output path handling (resolve paths and keep writes inside the declared output directory)
- Validate user input before passing to Pillow
- Don't execute arbitrary code from image metadata

Stability (per mission.md Non-Functional Requirements):
- `ImageOps.exif_transpose()` applied immediately after open
- Alpha flattened onto a background color when target format lacks alpha
- `DecompressionBombError` caught per file as a recoverable error (not a crash)
- Writes are atomic: temp file in destination directory, then `os.replace()`; temp files cleaned up on failure
- Format aliases normalized (`jpg` == `jpeg`)
- Exit codes follow the 0/1/2 policy (success / partial / usage-or-total-failure)
- Optional format plugins (pillow-heif, pillow-avif-plugin, cairosvg) imported lazily, never at module top
- Subcommand modules imported lazily in `cli.py` so `--help` stays fast
- A single `Image` object is threaded through transform → edit → save (no re-opens between stages)
- Save defaults set: JPEG `optimize=True, progressive=True`; PNG `optimize=True`; WebP `method=6`
- Operation order preserved from the command line via Click callbacks (not argument order)
- Logs go to stderr, results to stdout; `-v/-q` respected
- ICC profiles preserved end-to-end by default (read from `img.info`, pass to `Image.save(icc_profile=...)`); never dropped silently
- Metadata handled per-channel (EXIF / XMP / IPTC / ICC are independent); `--strip-metadata` keeps ICC by design
- Metadata bytes are passed through opaquely — no parsing, no transformation of user fields
- Multi-frame inputs respect `--frames first|all|N`; silent frame loss to single-frame formats emits a warning
- Animation metadata (duration, loop, disposal) copied through when output supports animation
```

## Generate Documentation

```
Generate README.md for imgconv.

Context:
- See specs/mission.md for project description, audience, and principles
- See specs/roadmap.md for current feature set (note which phases are complete)
- See specs/tech-stack.md for installation requirements

Structure:
1. Project title + badges (Python version, license)
2. One-paragraph description (from mission.md)
3. Features list (grouped by category: conversion, transform, editing)
4. Installation: pip install imgconv, optional deps for HEIC/AVIF/SVG
5. Quick Start: 3-4 common examples
6. Full Usage: All commands with options and examples
7. Supported Formats: Table with read/write support per format
8. Configuration: Any env vars or config files
9. Contributing: How to set up dev environment, run tests, lint
10. License

Keep examples copy-pasteable. Show real commands with realistic file names.
```

## Bootstrap pyproject.toml

```
Create the pyproject.toml for imgconv.

Context:
- See specs/tech-stack.md "Packaging (pyproject.toml)" for the full spec

Requirements:
- Use the exact structure from tech-stack.md
- Entry point: imgconv = "imgconv.cli:cli"
- Core deps: Pillow>=10.0, click>=8.0, tqdm>=4.60
- Optional dep groups: [heic], [avif], [svg], [all], [dev]
- [dev] includes: pytest>=7.0, ruff>=0.1, pytest-cov>=4.0
- Ruff config: line-length=99, target-version="py310"
- Pytest config: testpaths=["tests"]
- Add [build-system] with setuptools>=68.0 and wheel
- Add project metadata: description, license (MIT), authors, classifiers
- Add project.urls: Homepage, Repository, Issues
- No setup.py or setup.cfg — pyproject.toml is the single source of truth
```

## Set Up CI/CD

```
Create GitHub Actions CI workflow for imgconv.

Context:
- See specs/roadmap.md Phase 5 for CI requirements
- See specs/tech-stack.md for dev tooling (pytest, ruff)

File: .github/workflows/ci.yml

Requirements:
- Trigger on push to main and pull requests
- Matrix: Python 3.10, 3.11, 3.12 × ubuntu-latest, macos-latest
- Steps:
  1. Checkout
  2. Set up Python (actions/setup-python@v5)
  3. Install package with dev deps: pip install -e ".[all,dev]"
  4. Lint: ruff check src/ tests/
  5. Format check: ruff format --check src/ tests/
  6. Test: pytest --cov=imgconv --cov-report=xml
  7. Upload coverage (optional, codecov)
- Cache pip downloads for speed
- Fail fast on lint errors (run lint before tests)

Also create .pre-commit-config.yaml:
- ruff check --fix
- ruff format
- Configured for Python 3.10+
```

## Add a New CLI Command

```
Add a new [COMMAND] subcommand to imgconv.

Context:
- See specs/tech-stack.md for CLI framework (Click)
- See src/imgconv/cli.py for existing command structure

Pattern to follow:
1. Define the command with @cli.command() in cli.py
2. Add Click options/arguments with proper help text and types
3. Implement logic in the appropriate module (converter.py, transform.py, edit.py)
4. Call the module function from the CLI handler
5. Handle errors and print user-friendly messages
6. Add tests using Click's CliRunner

Requirements:
- Include --help text for the command and every option
- Validate inputs before processing (fail fast with clear message)
- Return appropriate exit codes
- Add the command to README.md usage section
- Write at least 3 tests: happy path, invalid input, edge case
```
