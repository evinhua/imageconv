# Tech Stack

## Language
- **Python 3.10+**
- Rationale: Rich ecosystem for image processing, fast prototyping, cross-platform, excellent CLI libraries

## Core Libraries

| Library | Purpose | Rationale |
|---------|---------|-----------|
| Pillow | Image I/O, conversion, editing | Industry standard, supports PNG/JPEG/WebP/BMP/TIFF/GIF/ICO |
| click | CLI framework | Clean decorator-based API, auto-generated help, composable commands |
| pillow-heif | HEIC/HEIF support | Extends Pillow with HEIF codec |
| pillow-avif-plugin | AVIF support | Extends Pillow with AVIF codec |
| CairoSVG | SVG rasterization (input) | Reliable SVG-to-PNG rendering (requires system cairo lib) |
| vtracer | SVG vectorization (output) | Rust-based image tracer, converts raster to vector paths. No system deps. |
| tqdm | Progress bars | Lightweight, integrates with any iterable |

## Development Tools

| Tool | Purpose |
|------|---------|
| pytest | Testing |
| ruff | Linting and formatting |
| pyproject.toml | Project configuration and dependency management |
| pip / venv | Package and environment management |

## Project Structure
```
imgconv/
├── pyproject.toml
├── README.md
├── src/
│   └── imgconv/
│       ├── __init__.py
│       ├── cli.py          # CLI entry point and argument parsing
│       ├── converter.py    # Format conversion logic
│       ├── pipeline.py     # Ordered operation pipeline executor
│       ├── transform.py    # Resize, crop, rotate, flip
│       ├── edit.py         # Brightness, contrast, filters
│       ├── formats.py      # Format plugin registry and lazy loaders
│       └── utils.py        # Shared helpers
├── tests/
│   ├── conftest.py
│   ├── test_converter.py
│   ├── test_transform.py
│   ├── test_edit.py
│   └── test_pipeline.py
└── specs/
    ├── mission.md
    ├── roadmap.md
    └── tech-stack.md
```

## Architecture Patterns

### Pipeline abstraction
Operations (transforms and edits) are collected in command-line order into a `Pipeline` — a list of `Operation` callables. The pipeline executor applies them sequentially to a single `Image` object:
```python
pipeline = [Resize(800, 600), Brightness(1.2), Rotate(90)]
img = reduce(lambda im, op: op(im), pipeline, img)
```
Each `Operation` is a dataclass with an `__call__(self, img: Image) -> Image` method. This makes operations testable in isolation and composable without Click coupling.

### Format plugin registry
Optional format support (HEIC, AVIF, SVG) uses a centralized registry in `formats.py`:
```python
FORMAT_PLUGINS = {
    "heic": ("pillow_heif", "pip install imgconv[heic]"),
    "avif": ("pillow_avif_plugin", "pip install imgconv[avif]"),
    "svg": ("cairosvg", "pip install imgconv[svg]"),
}
```
A single `ensure_format(fmt)` function handles lazy import, registration, and user-facing error messages with install hints. No format plugin is imported at module level.

## Packaging (pyproject.toml)

```toml
[project]
name = "imgconv"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = ["Pillow>=10.0", "click>=8.0", "tqdm>=4.60"]

[project.optional-dependencies]
heic = ["pillow-heif>=0.10"]
avif = ["pillow-avif-plugin>=1.3"]
svg = ["CairoSVG>=2.7", "vtracer>=0.6"]
all = ["pillow-heif>=0.10", "pillow-avif-plugin>=1.3", "CairoSVG>=2.7", "vtracer>=0.6"]
dev = ["pytest>=7.0", "ruff>=0.1", "pytest-cov>=4.0"]

[project.scripts]
imgconv = "imgconv.cli:cli"

[tool.ruff]
line-length = 99
target-version = "py310"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

## Rationale for Key Choices
- **Python over Rust/Go:** Pillow provides mature format support out of the box; no need for low-level performance optimization for a CLI tool processing files sequentially or with simple parallelism.
- **Click over argparse:** Cleaner API, better subcommand support, automatic help generation.
- **Pillow over OpenCV:** Lighter weight, simpler API for format conversion and basic edits. OpenCV is overkill for this use case.
- **vtracer over potrace:** vtracer handles full-color images natively (potrace is monochrome only). Rust-based with Python bindings — no system library dependencies, fast, and produces clean SVG output with configurable tracing modes.
