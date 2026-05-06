"""Shared helpers: file discovery, path safety, atomic writes."""

from __future__ import annotations

import glob as globmod
import os
import tempfile
from pathlib import Path

FORMAT_ALIASES: dict[str, str] = {
    "jpg": "jpeg",
    "jpeg": "jpeg",
    "png": "png",
    "webp": "webp",
    "bmp": "bmp",
    "tiff": "tiff",
    "tif": "tiff",
    "gif": "gif",
    "ico": "ico",
    "heic": "heic",
    "heif": "heic",
    "avif": "avif",
    "svg": "svg",
}

PILLOW_FORMAT_MAP: dict[str, str] = {
    "jpeg": "JPEG",
    "png": "PNG",
    "webp": "WEBP",
    "bmp": "BMP",
    "tiff": "TIFF",
    "gif": "GIF",
    "ico": "ICO",
}

NO_ALPHA_FORMATS = {"jpeg", "bmp"}

SAVE_DEFAULTS: dict[str, dict] = {
    "JPEG": {"optimize": True, "progressive": True},
    "PNG": {"optimize": True},
    "WEBP": {"method": 6},
}


def normalize_format(fmt: str) -> str:
    """Normalize a format string to canonical lowercase name."""
    key = fmt.lower().strip(".")
    if key not in FORMAT_ALIASES:
        raise ValueError(f"Unsupported format: '{fmt}'")
    return FORMAT_ALIASES[key]


def infer_format_from_path(path: Path) -> str | None:
    """Infer format from file extension, returns canonical name or None."""
    ext = path.suffix.lower().lstrip(".")
    return FORMAT_ALIASES.get(ext)


def expand_inputs(patterns: tuple[str, ...]) -> list[Path]:
    """Expand glob patterns and file paths into a list of existing files."""
    results: list[Path] = []
    for pattern in patterns:
        if pattern == "-":
            results.append(Path("-"))
            continue
        expanded = globmod.glob(pattern, recursive=True)
        if not expanded:
            # Treat as literal path
            p = Path(pattern)
            if p.is_file():
                results.append(p)
        else:
            results.extend(Path(f) for f in expanded if Path(f).is_file())
    return results


def resolve_output_path(
    input_path: Path, fmt: str, output_dir: Path | None, force: bool
) -> Path:
    """Determine output path, handling collisions with numeric suffix."""
    ext = fmt if fmt != "jpeg" else "jpg"
    stem = input_path.stem
    parent = output_dir if output_dir else input_path.parent

    candidate = parent / f"{stem}.{ext}"
    if not force and candidate.exists() and candidate != input_path:
        counter = 1
        while candidate.exists():
            candidate = parent / f"{stem}_{counter}.{ext}"
            counter += 1
    return candidate


def atomic_write_context(target: Path):
    """Context manager for atomic file writes. Yields a temp path; replaces on success."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        suffix=".tmp", prefix=target.stem + ".", dir=target.parent
    )
    os.close(fd)
    return Path(tmp_path)


def finalize_atomic_write(tmp_path: Path, target: Path) -> None:
    """Move temp file to final target atomically."""
    os.replace(tmp_path, target)


def cleanup_tmp(tmp_path: Path) -> None:
    """Remove temp file on failure."""
    try:
        tmp_path.unlink(missing_ok=True)
    except OSError:
        pass


def is_stdout(path: Path | str) -> bool:
    """Check if output target is stdout."""
    return str(path) == "-"


def validate_output_dir(output_dir: Path) -> Path:
    """Ensure output directory exists and is a directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    if not output_dir.is_dir():
        raise ValueError(f"Output path is not a directory: {output_dir}")
    return output_dir.resolve()
