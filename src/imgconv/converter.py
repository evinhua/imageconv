"""Core image conversion logic."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from .pipeline import Operation, run_pipeline
from .utils import (
    NO_ALPHA_FORMATS,
    PILLOW_FORMAT_MAP,
    SAVE_DEFAULTS,
    atomic_write_context,
    cleanup_tmp,
    finalize_atomic_write,
)


def open_image(path: Path, stdin_data: bytes | None = None) -> Image.Image:
    """Open an image, applying EXIF transpose. Handles stdin."""
    if str(path) == "-" and stdin_data is not None:
        import io

        img = Image.open(io.BytesIO(stdin_data))
    else:
        img = Image.open(path)

    img = ImageOps.exif_transpose(img)
    return img


def flatten_alpha(img: Image.Image, background: str = "white") -> Image.Image:
    """Composite RGBA image onto opaque background."""
    if img.mode in ("RGBA", "LA", "PA"):
        bg = Image.new("RGB", img.size, background)
        bg.paste(img, mask=img.split()[-1])
        return bg
    return img


def prepare_for_save(img: Image.Image, fmt: str, background: str = "white") -> Image.Image:
    """Prepare image for saving in target format."""
    if fmt in NO_ALPHA_FORMATS:
        img = flatten_alpha(img, background)
    if fmt == "jpeg" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    return img


def get_save_kwargs(fmt: str, quality: int | None, keep_metadata: bool, exif_data: bytes | None) -> dict[str, Any]:
    """Build save keyword arguments for a format."""
    pillow_fmt = PILLOW_FORMAT_MAP.get(fmt, fmt.upper())
    kwargs: dict[str, Any] = {"format": pillow_fmt}
    kwargs.update(SAVE_DEFAULTS.get(pillow_fmt, {}))
    if quality is not None and fmt in ("jpeg", "webp", "png"):
        kwargs["quality"] = quality
    if keep_metadata and exif_data:
        kwargs["exif"] = exif_data
    return kwargs


def save_as_svg(img: Image.Image, output_path: Path, trace: str | None = None) -> None:
    """Save image as SVG. trace can be None, 'spline', 'polygon', or 'pixel'."""
    if trace:
        _trace_to_svg(img, output_path, trace)
    else:
        _embed_as_svg(img, output_path)


def _embed_as_svg(img: Image.Image, output_path: Path) -> None:
    """Embed raster image as base64 inside SVG."""
    import base64
    import io

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    svg = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{img.width}" height="{img.height}" '
        f'viewBox="0 0 {img.width} {img.height}">\n'
        f'  <image width="{img.width}" height="{img.height}" '
        f'href="data:image/png;base64,{b64}"/>\n'
        f'</svg>\n'
    )
    output_path.write_text(svg)


def _trace_to_svg(img: Image.Image, output_path: Path, mode: str = "spline") -> None:
    """Vectorize raster image to SVG paths using vtracer.

    Modes:
        spline  — smooth curves, good for organic shapes/photos
        polygon — straight edges, best for geometric shapes/logos/UI
        pixel   — pixel-perfect, 1:1 pixel-to-rect (smallest detail preserved)
    """
    try:
        import vtracer
    except ImportError:
        raise RuntimeError(
            "Vectorization requires vtracer. Install with: pip install imgconv[svg]"
        )

    import io

    buf = io.BytesIO()
    img.convert("RGBA").save(buf, format="PNG")

    # Presets tuned for different content types
    presets = {
        "spline": {
            "mode": "spline",
            "filter_speckle": 4,
            "color_precision": 6,
            "corner_threshold": 60,
            "length_threshold": 4.0,
            "splice_threshold": 45,
            "path_precision": 3,
        },
        "polygon": {
            "mode": "polygon",
            "filter_speckle": 2,
            "color_precision": 8,
            "corner_threshold": 90,
            "length_threshold": 2.0,
            "splice_threshold": 90,
            "path_precision": 5,
        },
        "pixel": {
            "mode": "polygon",
            "filter_speckle": 0,
            "color_precision": 8,
            "corner_threshold": 90,
            "length_threshold": 0.0,
            "splice_threshold": 90,
            "path_precision": 8,
        },
    }

    params = presets.get(mode, presets["polygon"])

    svg_str = vtracer.convert_raw_image_to_svg(
        buf.getvalue(),
        img_format="png",
        colormode="color",
        hierarchical="stacked",
        max_iterations=10,
        **params,
    )
    output_path.write_text(svg_str)


def convert_single(
    input_path: Path,
    output_path: Path,
    fmt: str,
    operations: list[Operation] | None = None,
    quality: int | None = None,
    background: str = "white",
    keep_metadata: bool = False,
    dry_run: bool = False,
    stdin_data: bytes | None = None,
    trace: str | None = None,
) -> str | None:
    """Convert a single image. Returns error message on failure, None on success."""
    try:
        img = open_image(input_path, stdin_data)
    except Image.DecompressionBombError:
        return f"{input_path}: decompression bomb — skipped"
    except Exception as e:
        return f"{input_path}: failed to open — {e}"

    if dry_run:
        return None

    try:
        # Capture EXIF before transforms
        exif_data = img.info.get("exif") if keep_metadata else None

        # Run pipeline
        if operations:
            img = run_pipeline(img, operations)

        # Prepare for target format
        if fmt != "svg":
            img = prepare_for_save(img, fmt, background)

        # Save atomically
        if fmt == "svg":
            save_as_svg(img, output_path, trace=trace)
        elif str(output_path) == "-":
            kwargs = get_save_kwargs(fmt, quality, keep_metadata, exif_data)
            img.save(sys.stdout.buffer, **kwargs)
        else:
            kwargs = get_save_kwargs(fmt, quality, keep_metadata, exif_data)
            tmp_path = atomic_write_context(output_path)
            try:
                img.save(tmp_path, **kwargs)
                finalize_atomic_write(tmp_path, output_path)
            except Exception:
                cleanup_tmp(tmp_path)
                raise
    except Exception as e:
        return f"{input_path}: conversion failed — {e}"
    finally:
        img.close()

    return None
