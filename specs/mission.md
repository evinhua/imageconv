# Mission

## Project Name
**imgconv** — A powerful CLI image converter and editor.

## One-Line Description
A command-line tool for batch image format conversion, resizing, and editing.

## Problem Statement
Converting images between formats, resizing, and applying edits typically requires opening heavy GUI applications or using fragmented online tools. Developers and power users need a fast, scriptable CLI tool that handles all common image operations in one place.

## Target Audience
- Developers and DevOps engineers automating image pipelines
- Power users who prefer CLI workflows
- Content creators needing batch image processing

## Success Criteria
- Supports all major image formats (PNG, JPEG, WebP, BMP, TIFF, GIF, SVG, HEIC, AVIF, ICO)
- Batch processing of multiple files with glob patterns
- Resize, crop, rotate, flip, and adjust brightness/contrast/saturation
- Fast execution with clear progress feedback
- Cross-platform (macOS, Linux, Windows)

## Core Principles
- **Simplicity** — Common tasks should be one-liners
- **Composability** — Operations can be chained together
- **Speed** — Leverage efficient libraries and parallel processing
- **Predictability** — Clear output, no surprises with file overwrites

## Non-Functional Requirements
These apply to every phase and module. Generated code must honor them by default.

### Correctness & safety
- **EXIF orientation** — Normalize with `ImageOps.exif_transpose()` immediately after open, before any transform/edit. Phone photos must not render sideways.
- **Alpha-channel flattening** — When saving to a format that lacks alpha (JPEG, BMP), composite the image onto a white background (configurable via `--background`) rather than crashing or dropping the channel silently.
- **Decompression-bomb protection** — Catch `PIL.Image.DecompressionBombError` per file and report it as a recoverable error. Do not raise `Image.MAX_IMAGE_PIXELS` without an explicit flag.
- **Atomic writes** — Write outputs to a sibling temp file (`<name>.<ext>.tmp`) and `os.replace()` on success. Never leave half-written files if the process is interrupted.
- **Format aliases** — Accept `jpg`/`jpeg`/`JPEG` as equivalent. Normalize to canonical Pillow names internally.
- **Path safety** — Resolve and validate output paths; never write outside the user-specified output directory.
- **No code execution from metadata** — Do not evaluate EXIF/XMP fields as code; treat all metadata as opaque bytes.

### ICC color profiles
- **Preserve by default** — Read `img.info.get("icc_profile")` on open and pass it through to `Image.save(..., icc_profile=...)` for every format that supports it (JPEG, PNG, WebP, TIFF). Dropping the profile silently shifts colors on wide-gamut displays — do not do it.
- **`--strip-profile`** — Explicitly discard the embedded ICC profile.
- **`--convert-profile {sRGB,display-p3,...}`** — Convert pixel data into the target profile (via `ImageCms.buildTransformFromOpenProfiles`) before saving; embed the target profile in the output.
- **CMYK handling** — If source is CMYK and target format is RGB-only (PNG, WebP), convert via the embedded CMYK profile to sRGB when available; fall back to Pillow's default `convert("RGB")` with a warning when no profile is embedded.
- **ICC is independent of EXIF** — Stripping EXIF must not strip ICC, and vice versa.

### Multi-frame images (GIF, animated WebP, APNG, multi-page TIFF)
- **Frame policy flag** — `--frames {first,all,N}` where:
  - `first` (default): process frame 0 only; matches existing single-frame behavior for non-animated inputs.
  - `all`: process every frame. When the output format supports animation (GIF, WebP, APNG, multi-page TIFF), write an animated output preserving frame durations and loop count. When it doesn't (JPEG, BMP), write one output per frame using the `{stem}_{frame:04d}.{ext}` naming pattern.
  - `N` (integer): process the Nth frame only (0-indexed); error if `N >= img.n_frames`.
- **Animation metadata** — When writing animated output, copy `duration`, `loop`, and `disposal` from the source. Expose `--fps N` and `--loop N` overrides.
- **Transforms apply per-frame** — Resize/crop/rotate/filter operations run on each frame independently via `ImageSequence.Iterator`. The pipeline stays the same; it's just looped.
- **Detect silently-dropped frames** — If a multi-frame source is written to a single-frame format without `--frames` set, emit a warning naming the dropped frame count.

### Metadata handling (granular)
Metadata is not one blob — EXIF, XMP, IPTC, and ICC are independent channels and users typically want different policies per channel. `--strip-metadata` / `--keep-metadata` are too coarse on their own.
- **Per-channel flags** — `--strip-exif`, `--strip-xmp`, `--strip-iptc`, `--strip-profile` (for ICC). Each can be combined.
- **Convenience flags** — `--strip-metadata` strips EXIF + XMP + IPTC but **keeps ICC** (so colors survive). `--strip-all` strips everything including ICC. `--keep-metadata` preserves everything supported by the target format.
- **Defaults** — Preserve ICC always unless explicitly stripped. Preserve EXIF/XMP/IPTC when the target format supports them; drop silently with a `-v` log line when it doesn't.
- **Pass-through, not parse** — Read metadata as opaque bytes from `img.info` (`exif`, `xmp`, `icc_profile`) and pass straight to `Image.save()`. Never parse, evaluate, or transform user metadata fields.

### Output conflict resolution
- **Batch filename collisions** — When multiple input files would produce the same output filename (e.g., `a/foo.png` and `b/foo.png` both converting to `out/foo.jpeg`), append a numeric suffix: `foo.jpeg`, `foo_1.jpeg`, `foo_2.jpeg`. Log a warning when this occurs.
- **Format inference from extension** — Allow `imgconv convert photo.png photo.jpg` (infer target format from output file extension) as shorthand for `--format jpeg`. Explicit `--format` takes precedence.

### SVG rasterization dimensions
- Default output size: use the SVG's `viewBox` / `width`/`height` attributes at 96 DPI.
- `--dpi N` overrides the default DPI for SVG inputs.
- `--resize WxH` after SVG rasterization scales the rasterized bitmap (SVG is rasterized first, then transforms apply).
- If the SVG has no intrinsic dimensions, default to 1024×1024 and emit a warning.

### SVG vectorization (raster → SVG)
- **`--trace` mode** — Convert raster images to true vector SVG using path tracing (vtracer).
- **Trace presets:**
  - `polygon` — Straight edges, sharp corners. Best for geometric shapes, logos, UI elements, diagrams.
  - `spline` — Smooth Bézier curves. Best for photos, organic shapes, illustrations.
  - `pixel` — Pixel-perfect reproduction. Every pixel boundary preserved. Best for pixel art and icons.
- **Without `--trace`** — Raster images are embedded as base64 PNG inside an SVG wrapper (lossless, fast).
- **Pipeline integration** — Transforms/edits apply before tracing, so `--resize 200x200 --trace polygon` resizes first, then vectorizes.
- **Dependency** — Vectorization requires `vtracer` (`pip install imgconv[svg]`). Missing dependency produces a clear install hint and exit code 2.

### Stdin/stdout support
- Accept `-` as input to read image data from stdin.
- Accept `-` as output (or `--output -`) to write the result to stdout.
- When writing to stdout, suppress progress bars and summary lines (only emit the binary image data).
- Stdin/stdout mode processes exactly one image (no batch).

### Exit-code policy
- `0` — all requested files processed successfully
- `1` — partial success (at least one file failed, at least one succeeded)
- `2` — total failure or usage error (bad flags, no matching files, all conversions failed)

### Performance defaults
- **Lazy imports** — Optional format plugins (`pillow-heif`, `pillow-avif-plugin`, `cairosvg`) must be imported only when a relevant format is actually touched. `imgconv --help` must not pay their import cost.
- **Lazy subcommand registration** — `cli.py` should defer heavy module imports until the subcommand is invoked.
- **Single in-memory pipeline** — Open once; chain transform → edit → save on the same `Image` object. Do not re-open or round-trip through disk between stages.
- **Threading by default for batch** — Use `ThreadPoolExecutor` (Pillow releases the GIL for decode/encode). Fall back to `ProcessPoolExecutor` only when explicitly requested or for known CPU-bound filter chains.
- **Worker count cap** — Default workers: `min(os.cpu_count(), 8, len(files))`. I/O-bound image work rarely benefits from more than 8 threads; capping also avoids file-descriptor exhaustion on large batches.
- **Save defaults** — JPEG: `optimize=True, progressive=True`. PNG: `optimize=True`. WebP: `method=6`. Users can override.
- **Shrink shortcut** — Use `Image.thumbnail()` when reducing size with aspect ratio preserved; it's in-place and faster than `resize()`.

### CLI ergonomics
- `--version` flag on the root command.
- `-v/--verbose` and `-q/--quiet` for log verbosity. Logs go to **stderr**; machine-readable results go to **stdout**.
- Stable, greppable summary line on batch completion.
- Option order on the command line determines operation order (transforms and edits).
