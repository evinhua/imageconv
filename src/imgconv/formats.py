"""Format plugin registry with lazy loading for optional dependencies."""

from __future__ import annotations

import sys

FORMAT_PLUGINS: dict[str, tuple[str, str]] = {
    "heic": ("pillow_heif", "pip install imgconv[heic]"),
    "avif": ("pillow_avif_plugin", "pip install imgconv[avif]"),
    "svg": ("cairosvg", "pip install imgconv[svg]"),
}

_registered: set[str] = set()


def ensure_format(fmt: str) -> None:
    """Lazily import and register a format plugin. Raises SystemExit on missing dep."""
    if fmt not in FORMAT_PLUGINS or fmt in _registered:
        return

    module_name, install_hint = FORMAT_PLUGINS[fmt]
    try:
        if fmt == "heic":
            import pillow_heif

            pillow_heif.register_heif_opener()
        elif fmt == "avif":
            import pillow_avif_plugin  # noqa: F401 — registers on import
        elif fmt == "svg":
            import cairosvg  # noqa: F401 — availability check
        _registered.add(fmt)
    except (ImportError, OSError):
        print(
            f"{fmt.upper()} support requires {module_name} and its system dependencies. "
            f"Install with: {install_hint}",
            file=sys.stderr,
        )
        if fmt == "svg":
            print(
                "  Note: CairoSVG also requires the cairo system library.\n"
                "  On macOS: brew install cairo\n"
                "  On Ubuntu/Debian: apt install libcairo2-dev",
                file=sys.stderr,
            )
        raise SystemExit(2)
