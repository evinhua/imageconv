# imgconv

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A powerful CLI image converter and editor for batch format conversion, resizing, editing, and SVG vectorization.

## Features

**Conversion:** PNG, JPEG, WebP, BMP, TIFF, GIF, ICO, HEIC, AVIF, SVG  
**Transforms:** Resize (WxH, %), crop, rotate, flip  
**Editing:** Brightness, contrast, saturation, sharpen, blur, grayscale  
**SVG Vectorization:** Convert raster images to vector SVG with trace modes (polygon, spline, pixel)  
**Batch:** Glob patterns, parallel processing, progress bars  
**Safety:** Atomic writes, EXIF transpose, alpha flattening, no overwrites without `--force`

## Installation

```bash
pip install imgconv

# Optional format support
pip install imgconv[heic]    # HEIC/HEIF
pip install imgconv[avif]    # AVIF
pip install imgconv[svg]     # SVG rasterization + vectorization (CairoSVG + vtracer)
pip install imgconv[all]     # All optional formats
```

**Note:** SVG rasterization (reading SVG files) also requires the system cairo library:
- macOS: `brew install cairo`
- Ubuntu/Debian: `apt install libcairo2-dev`

SVG vectorization (writing SVG via `--trace`) uses vtracer and has no system dependencies.

## Quick Start

```bash
# Convert a single image
imgconv convert photo.png --format jpeg

# Batch convert all PNGs to WebP
imgconv convert "*.png" --format webp --output ./converted/

# Resize and convert
imgconv convert photo.jpg --format png --resize 800x600

# Chain operations (applied in command-line order)
imgconv convert photo.png --format jpeg --resize 50% --brightness 1.2 --sharpen

# Vectorize to SVG (geometric shapes)
imgconv convert logo.png --format svg --trace polygon --output logo.svg

# Inspect image metadata
imgconv inspect photo.jpg
```

## Usage

### Convert

```bash
imgconv convert <inputs...> --format <fmt> [options]

# Format inference from output extension
imgconv convert photo.png -o output.jpg

# Pipe through stdin/stdout
cat photo.png | imgconv convert - --format jpeg --output -

# Parallel batch with progress
imgconv convert "photos/**/*.png" --format webp --output ./out/ --workers 4

# Dry run
imgconv convert "*.bmp" --format png --dry-run
```

### SVG Vectorization

Convert raster images to true vector SVG paths:

```bash
# Geometric shapes (logos, UI, diagrams) — sharp straight edges
imgconv convert logo.png -f svg --trace polygon -o logo.svg

# Smooth curves (illustrations, organic shapes)
imgconv convert art.png -f svg --trace spline -o art.svg

# Pixel-perfect (pixel art, icons)
imgconv convert icon.png -f svg --trace pixel -o icon.svg

# Without --trace: embeds raster as base64 in SVG wrapper
imgconv convert photo.png -f svg -o photo.svg
```

| Trace Mode | Best For | Edges |
|------------|----------|-------|
| `polygon` | Geometric shapes, logos, UI, diagrams | Straight lines, sharp corners |
| `spline` | Photos, illustrations, organic shapes | Smooth Bézier curves |
| `pixel` | Pixel art, small icons | Exact pixel boundaries |

**Tip:** For cleaner vectorization, resize or sharpen first:
```bash
imgconv convert logo.png -f svg --resize 200x200 --sharpen --trace polygon -o logo.svg
```

### Inspect

```bash
imgconv inspect <files...> [--json]

# Human-readable
imgconv inspect photo.jpg
# photo.jpg:
#   Format: JPEG | Mode: RGB
#   Size: 1920×1080 | File: 245832 bytes

# Machine-readable
imgconv inspect "*.png" --json
```

### Options Reference

| Option | Description |
|--------|-------------|
| `--format, -f` | Target format (png, jpeg, webp, bmp, tiff, gif, svg) |
| `--output, -o` | Output file or directory |
| `--quality, -Q` | Compression quality (1-100) |
| `--force` | Overwrite existing files |
| `--background` | Background color for alpha flattening (default: white) |
| `--keep-metadata` | Preserve EXIF data |
| `--strip-metadata` | Remove all metadata |
| `--resize` | Resize: `800x600` or `50%` |
| `--crop` | Crop: `X,Y,W,H` |
| `--rotate` | Rotate degrees |
| `--flip` | `horizontal` or `vertical` |
| `--brightness` | Factor (1.0 = unchanged) |
| `--contrast` | Factor (1.0 = unchanged) |
| `--saturation` | Factor (1.0 = unchanged) |
| `--sharpen` | Apply UnsharpMask |
| `--edge-sharpen` | Denoise + posterize for clean SVG edges (level 2-8, lower = sharper) |
| `--blur` | Gaussian blur radius |
| `--grayscale` | Convert to grayscale |
| `--trace` | SVG vectorization: `polygon`, `spline`, or `pixel` |
| `--dpi` | DPI for SVG rasterization (default: 96) |
| `--workers` | Parallel worker count |
| `--parallel` | `thread` (default) or `process` |
| `--no-progress` | Disable progress bar |
| `--dry-run` | Preview without writing |

### Exit Codes

- `0` — all files converted successfully
- `1` — partial success (some failed, some succeeded)
- `2` — total failure or usage error

## Supported Formats

| Format | Read | Write | Notes |
|--------|------|-------|-------|
| PNG | ✓ | ✓ | |
| JPEG | ✓ | ✓ | |
| WebP | ✓ | ✓ | |
| BMP | ✓ | ✓ | |
| TIFF | ✓ | ✓ | |
| GIF | ✓ | ✓ | |
| ICO | ✓ | ✓ | |
| HEIC | ✓ | ✓ | Requires `imgconv[heic]` |
| AVIF | ✓ | ✓ | Requires `imgconv[avif]` |
| SVG | ✓ | ✓ | Read: rasterize (requires cairo). Write: embed or trace via `--trace` |

## Development

```bash
git clone https://github.com/imgconv/imgconv.git
cd imgconv
python -m venv .venv && source .venv/bin/activate
pip install -e ".[all,dev]"

# Run tests
pytest

# Lint
ruff check src/ tests/
ruff format src/ tests/

# Pre-commit hooks
pip install pre-commit
pre-commit install
```

## License

MIT
# License

MIT
