"""CLI entry point for imgconv."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import click

from . import __version__


class OrderedOps:
    """Collect operations in command-line order via Click callbacks."""

    def __init__(self):
        self.ops: list[tuple[str, Any]] = []

    def append(self, name: str, value):
        self.ops.append((name, value))


pass_ops = click.make_pass_decorator(OrderedOps, ensure=True)


def _op_callback(op_name):
    """Create a Click callback that appends an operation to the ordered list."""

    def callback(ctx, param, value):
        if value is None or value is False or value == ():
            return value
        ops = ctx.ensure_object(OrderedOps)
        ops.append(op_name, value)
        return value

    return callback


@click.group()
@click.version_option(__version__, prog_name="imgconv")
@click.option("-v", "--verbose", is_flag=True, help="Verbose output.")
@click.option("-q", "--quiet", is_flag=True, help="Suppress non-error output.")
@click.pass_context
def cli(ctx, verbose, quiet):
    """imgconv — A powerful CLI image converter and editor."""
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    ctx.obj["quiet"] = quiet


@cli.command()
@click.argument("inputs", nargs=-1, required=True)
@click.option("--format", "-f", "fmt", help="Target format (png, jpeg, webp, etc.).")
@click.option("--output", "-o", "output", help="Output file or directory.")
@click.option("--quality", "-Q", type=int, help="Compression quality (1-100).")
@click.option("--force", is_flag=True, help="Overwrite existing files.")
@click.option("--background", default="white", help="Background color for alpha flattening.")
@click.option("--keep-metadata", is_flag=True, help="Preserve EXIF metadata.")
@click.option("--strip-metadata", is_flag=True, help="Strip all metadata.")
@click.option("--dry-run", is_flag=True, help="Preview operations without writing.")
@click.option("--dpi", type=int, help="DPI for SVG rasterization.")
@click.option("--workers", type=int, default=None, help="Number of parallel workers.")
@click.option("--parallel", "parallel_mode", type=click.Choice(["thread", "process"]), default="thread", help="Parallelism mode.")
@click.option("--no-progress", is_flag=True, help="Disable progress bar.")
@click.option("--trace", type=click.Choice(["spline", "polygon", "pixel"]), default=None, help="Vectorize to SVG: spline (smooth), polygon (geometric), pixel (exact).")
# Transform options (Phase 2)
@click.option("--resize", callback=_op_callback("resize"), expose_value=False, is_eager=False, help="Resize: WxH or N%.")
@click.option("--crop", callback=_op_callback("crop"), expose_value=False, is_eager=False, help="Crop: X,Y,W,H.")
@click.option("--rotate", type=float, callback=_op_callback("rotate"), expose_value=False, is_eager=False, help="Rotate degrees.")
@click.option("--flip", callback=_op_callback("flip"), expose_value=False, is_eager=False, help="Flip: horizontal or vertical.")
# Edit options (Phase 3)
@click.option("--brightness", type=float, callback=_op_callback("brightness"), expose_value=False, is_eager=False, help="Brightness factor.")
@click.option("--contrast", type=float, callback=_op_callback("contrast"), expose_value=False, is_eager=False, help="Contrast factor.")
@click.option("--saturation", type=float, callback=_op_callback("saturation"), expose_value=False, is_eager=False, help="Saturation factor.")
@click.option("--sharpen", is_flag=True, callback=_op_callback("sharpen"), expose_value=False, is_eager=False, help="Apply sharpening.")
@click.option("--edge-sharpen", type=int, default=None, callback=_op_callback("edge_sharpen"), expose_value=False, is_eager=False, help="Aggressive edge sharpening (number of passes, e.g. 1-3).")
@click.option("--blur", type=float, callback=_op_callback("blur"), expose_value=False, is_eager=False, help="Gaussian blur radius.")
@click.option("--grayscale", is_flag=True, callback=_op_callback("grayscale"), expose_value=False, is_eager=False, help="Convert to grayscale.")
@click.pass_context
def convert(ctx, inputs, fmt, output, quality, force, background, keep_metadata, strip_metadata, dry_run, dpi, workers, parallel_mode, no_progress, trace):
    """Convert images between formats with optional transforms and edits."""
    from .converter import convert_single
    from .formats import ensure_format
    from .utils import (
        expand_inputs,
        infer_format_from_path,
        is_stdout,
        normalize_format,
        resolve_output_path,
        validate_output_dir,
    )

    verbose = ctx.parent.params.get("verbose", False) if ctx.parent else False
    quiet = ctx.parent.params.get("quiet", False) if ctx.parent else False
    ops_obj = ctx.find_object(OrderedOps)
    operations = _build_operations(ops_obj.ops if ops_obj else [])

    # Resolve format
    target_fmt = None
    if fmt:
        try:
            target_fmt = normalize_format(fmt)
        except ValueError as e:
            click.echo(str(e), err=True)
            raise SystemExit(2)

    # Handle stdin
    stdin_data = None
    if "-" in inputs:
        stdin_data = sys.stdin.buffer.read()

    files = expand_inputs(inputs)
    if not files:
        click.echo("Error: no matching input files.", err=True)
        raise SystemExit(2)

    # Determine output directory
    output_dir = None
    output_is_file = False
    if output and output != "-":
        out_path = Path(output)
        if len(files) > 1 or out_path.suffix == "" or out_path.is_dir():
            output_dir = validate_output_dir(out_path)
        else:
            output_is_file = True

    # Infer format from output path if not explicit
    if not target_fmt and output_is_file:
        target_fmt = infer_format_from_path(Path(output))
    if not target_fmt and output and output != "-":
        pass  # will need --format

    if not target_fmt:
        click.echo("Error: specify --format or use an output path with extension.", err=True)
        raise SystemExit(2)

    # Ensure format plugin is available
    if target_fmt == "svg":
        # SVG output = embed raster as base64 in SVG (or trace if requested)
        pass
    else:
        ensure_format(target_fmt)

    # Handle SVG input
    if any(str(f).lower().endswith(".svg") for f in files if str(f) != "-"):
        ensure_format("svg")

    use_metadata = keep_metadata and not strip_metadata

    succeeded = 0
    failed = 0
    errors: list[str] = []

    # Build task list
    tasks = []
    for input_path in files:
        if output_is_file:
            out = Path(output)
        elif is_stdout(output or ""):
            out = Path("-")
        else:
            out = resolve_output_path(input_path, target_fmt, output_dir, force)

        if not force and str(out) != "-" and out.exists() and out != input_path:
            errors.append(f"{out}: already exists (use --force to overwrite)")
            failed += 1
            continue

        tasks.append((input_path, out))

    # Determine if parallel
    use_parallel = len(tasks) > 1 and not dry_run and str(output) != "-"
    show_progress = use_parallel and not no_progress and not quiet

    def _process_one(item):
        input_path, out = item
        if dry_run:
            return input_path, None, True
        if str(input_path).lower().endswith(".svg") and str(input_path) != "-":
            err = _convert_svg(input_path, out, target_fmt, operations, quality, dpi, dry_run)
        else:
            err = convert_single(
                input_path, out, target_fmt, operations, quality,
                background, use_metadata, dry_run, stdin_data, trace,
            )
        return input_path, err, err is None

    if dry_run:
        for input_path, out in tasks:
            click.echo(f"[dry-run] {input_path} → {out} ({target_fmt})", err=True)
            succeeded += 1
    elif use_parallel:
        import os
        from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

        max_workers = workers or min(os.cpu_count() or 4, 8, len(tasks))
        Executor = ProcessPoolExecutor if parallel_mode == "process" else ThreadPoolExecutor

        if show_progress:
            from tqdm import tqdm
            iterator = tqdm(tasks, desc="Converting", file=sys.stderr, unit="file")
        else:
            iterator = tasks

        with Executor(max_workers=max_workers) as pool:
            futures = {pool.submit(_process_one, t): t for t in tasks}
            from concurrent.futures import as_completed
            for future in as_completed(futures):
                _, err, ok = future.result()
                if ok:
                    succeeded += 1
                else:
                    errors.append(err)
                    failed += 1
                if show_progress:
                    iterator.update(1)

        if show_progress:
            iterator.close()
    else:
        for item in tasks:
            input_path, out = item
            if verbose:
                click.echo(f"{input_path} → {out}", err=True)
            _, err, ok = _process_one(item)
            if ok:
                succeeded += 1
            else:
                errors.append(err)
                failed += 1

    # Summary
    total = succeeded + failed
    if not quiet and str(output) != "-":
        click.echo(f"Converted {succeeded}/{total} files to {target_fmt.upper()}")

    for e in errors:
        click.echo(f"  ✗ {e}", err=True)

    if failed == total:
        raise SystemExit(2)
    elif failed > 0:
        raise SystemExit(1)


def _convert_svg(input_path, output_path, fmt, operations, quality, dpi, dry_run):
    """Rasterize SVG then process through pipeline."""
    try:
        import cairosvg
        from PIL import Image
        import io

        kwargs = {}
        if dpi:
            kwargs["dpi"] = dpi

        png_data = cairosvg.svg2png(url=str(input_path), **kwargs)
        img = Image.open(io.BytesIO(png_data))

        from .pipeline import run_pipeline
        from .converter import prepare_for_save, get_save_kwargs
        from .utils import atomic_write_context, finalize_atomic_write, cleanup_tmp

        if operations:
            img = run_pipeline(img, operations)

        img = prepare_for_save(img, fmt)
        save_kwargs = get_save_kwargs(fmt, quality, False, None)

        if str(output_path) == "-":
            img.save(sys.stdout.buffer, **save_kwargs)
        else:
            tmp = atomic_write_context(output_path)
            try:
                img.save(tmp, **save_kwargs)
                finalize_atomic_write(tmp, output_path)
            except Exception:
                cleanup_tmp(tmp)
                raise
        img.close()
        return None
    except Exception as e:
        return f"{input_path}: SVG conversion failed — {e}"


@cli.command()
@click.argument("inputs", nargs=-1, required=True)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
def inspect(inputs, as_json):
    """Print image metadata: dimensions, format, mode, size, EXIF summary."""
    import json as json_mod
    from .utils import expand_inputs

    files = expand_inputs(inputs)
    if not files:
        click.echo("Error: no matching input files.", err=True)
        raise SystemExit(2)

    results = []
    for f in files:
        try:
            from PIL import Image
            img = Image.open(f)
            info = {
                "file": str(f),
                "format": img.format,
                "mode": img.mode,
                "width": img.width,
                "height": img.height,
                "file_size": f.stat().st_size,
            }
            # EXIF summary
            exif = img.getexif()
            if exif:
                from PIL.ExifTags import TAGS
                exif_summary = {}
                for tag_id, val in list(exif.items())[:10]:
                    tag_name = TAGS.get(tag_id, str(tag_id))
                    exif_summary[tag_name] = str(val)[:100]
                info["exif"] = exif_summary
            img.close()
            results.append(info)
        except Exception as e:
            results.append({"file": str(f), "error": str(e)})

    if as_json:
        click.echo(json_mod.dumps(results, indent=2))
    else:
        for r in results:
            if "error" in r:
                click.echo(f"{r['file']}: ERROR — {r['error']}")
            else:
                click.echo(f"{r['file']}:")
                click.echo(f"  Format: {r['format']} | Mode: {r['mode']}")
                click.echo(f"  Size: {r['width']}×{r['height']} | File: {r['file_size']} bytes")
                if "exif" in r:
                    for k, v in r["exif"].items():
                        click.echo(f"  {k}: {v}")
                click.echo()


def _build_operations(op_tuples: list[tuple[str, Any]]) -> list:
    """Build Operation objects from collected (name, value) tuples."""
    if not op_tuples:
        return []

    from .transform import Resize, Crop, Rotate, Flip
    from .edit import Brightness, Contrast, Saturation, Sharpen, EdgeSharpen, Blur, Grayscale

    builders = {
        "resize": Resize.from_string,
        "crop": Crop.from_string,
        "rotate": Rotate,
        "flip": Flip,
        "brightness": Brightness,
        "contrast": Contrast,
        "saturation": Saturation,
        "sharpen": lambda _: Sharpen(),
        "edge_sharpen": EdgeSharpen,
        "blur": Blur,
        "grayscale": lambda _: Grayscale(),
    }

    operations = []
    for name, value in op_tuples:
        builder = builders.get(name)
        if builder:
            operations.append(builder(value))
    return operations
