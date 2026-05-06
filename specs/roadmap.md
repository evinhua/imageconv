# Roadmap

## Phase 1: MVP — Core Conversion ✅
**Goal:** Convert images between formats via CLI.

- [x] CLI argument parsing (input, output, format)
- [x] Support core formats: PNG, JPEG, WebP, BMP, TIFF, GIF
- [x] Single file conversion
- [x] Batch conversion with glob patterns (e.g., `*.png`)
- [x] Output directory option
- [x] Format inference from output file extension
- [x] Atomic writes (temp file + os.replace)
- [x] EXIF orientation normalization
- [x] Alpha-channel flattening for JPEG/BMP
- [x] Decompression bomb protection
- [x] Format alias normalization (jpg/jpeg/JPEG)
- [x] Exit-code policy (0/1/2)
- [x] Basic error handling and user feedback
- [ ] ICC color profile preservation by default
- [ ] Granular metadata flags (--strip-exif, --strip-xmp, --strip-iptc, --strip-profile)

## Phase 2: Resize & Transform ✅
**Goal:** Add geometric transformations.

- [x] Resize by dimensions (width x height)
- [x] Resize by percentage
- [x] Maintain aspect ratio (thumbnail for shrink)
- [x] Crop (X, Y, W, H with bounds validation)
- [x] Rotate (90°, 180°, 270° via transpose; arbitrary via BICUBIC)
- [x] Flip (horizontal, vertical)
- [x] Operations applied in command-line order via pipeline

## Phase 3: Image Editing ✅
**Goal:** Add color and quality adjustments.

- [x] Brightness adjustment (ImageEnhance)
- [x] Contrast adjustment (ImageEnhance)
- [x] Saturation adjustment (ImageEnhance.Color)
- [x] Sharpening (UnsharpMask)
- [x] Blur (GaussianBlur)
- [x] Grayscale conversion (ImageOps.grayscale → RGB)
- [x] Quality/compression level control (--quality)

## Phase 4: Advanced Formats & Features ✅
**Goal:** Expand format support and power-user features.

- [x] HEIC/HEIF support (via format plugin registry)
- [x] AVIF support (via format plugin registry)
- [x] SVG rasterization via CairoSVG (--dpi override)
- [x] SVG vectorization via vtracer (--trace polygon|spline|pixel)
- [x] SVG embed mode (base64 raster in SVG wrapper)
- [x] Parallel processing with ThreadPoolExecutor (default workers: min(cpu_count, 8, file_count))
- [x] ProcessPoolExecutor opt-in via `--parallel process`
- [x] Progress bar for batch jobs (tqdm, stderr, --no-progress)
- [x] Dry-run mode (--dry-run)
- [x] `inspect` subcommand (dimensions, format, mode, file size, EXIF summary, --json)
- [x] Stdin/stdout support (`-` as input/output)
- [x] Format inference from output file extension
- [x] No-overwrite protection (--force to override)
- [ ] ICO generation (multi-size)
- [ ] Multi-frame support: --frames first|all|N
- [ ] Animation metadata pass-through + --fps / --loop overrides
- [ ] ICC profile conversion: --convert-profile sRGB|display-p3
- [ ] CMYK→RGB conversion via embedded profile

## Phase 5: Developer Experience & CI ✅
**Goal:** Production-ready packaging, configuration, and automation.

- [x] pyproject.toml with optional dependency groups ([heic], [avif], [svg], [all], [dev])
- [x] GitHub Actions CI (ruff lint + pytest on Python 3.10–3.12, matrix across OS)
- [x] Pre-commit hooks (ruff check, ruff format)
- [x] README.md with badges, install instructions, usage examples
- [ ] Config file support (`.imgconvrc` or `imgconv.toml`)
- [ ] `py.typed` marker for downstream type checking

## Dependencies
- Phase 2 depends on Phase 1 (needs I/O pipeline)
- Phase 3 depends on Phase 1 (needs I/O pipeline)
- Phase 4 depends on Phases 1–3 (extends existing functionality)
- Phase 5 can start after Phase 1 (packaging) but completes after Phase 4
- Phases 2 and 3 can be developed in parallel
