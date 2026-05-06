"""Tests for converter module."""

import pytest
from PIL import Image

from imgconv.converter import convert_single, open_image, flatten_alpha


class TestOpenImage:
    def test_opens_png(self, tiny_png):
        img = open_image(tiny_png)
        assert img.size == (10, 10)
        img.close()

    def test_opens_jpeg(self, tiny_jpeg):
        img = open_image(tiny_jpeg)
        assert img.mode == "RGB"
        img.close()


class TestFlattenAlpha:
    def test_rgba_to_rgb(self):
        img = Image.new("RGBA", (5, 5), (255, 0, 0, 128))
        result = flatten_alpha(img)
        assert result.mode == "RGB"

    def test_rgb_unchanged(self):
        img = Image.new("RGB", (5, 5), (255, 0, 0))
        result = flatten_alpha(img)
        assert result is img


class TestConvertSingle:
    @pytest.mark.parametrize("target_fmt", ["jpeg", "webp", "bmp", "tiff", "gif", "png"])
    def test_format_conversion(self, tiny_png, output_dir, target_fmt):
        ext = "jpg" if target_fmt == "jpeg" else target_fmt
        out = output_dir / f"out.{ext}"
        err = convert_single(tiny_png, out, target_fmt)
        assert err is None
        assert out.exists()
        img = Image.open(out)
        assert img.size == (10, 10)
        img.close()

    def test_rgba_to_jpeg(self, tiny_rgba, output_dir):
        out = output_dir / "out.jpg"
        err = convert_single(tiny_rgba, out, "jpeg")
        assert err is None
        img = Image.open(out)
        assert img.mode == "RGB"
        img.close()

    def test_dry_run_no_file(self, tiny_png, output_dir):
        out = output_dir / "out.jpg"
        err = convert_single(tiny_png, out, "jpeg", dry_run=True)
        assert err is None
        assert not out.exists()

    def test_invalid_input(self, tmp_path, output_dir):
        bad = tmp_path / "bad.png"
        bad.write_text("not an image")
        out = output_dir / "out.jpg"
        err = convert_single(bad, out, "jpeg")
        assert err is not None
        assert "failed to open" in err

    def test_atomic_write_no_partial(self, tiny_png, output_dir):
        """Verify no .tmp files left after successful conversion."""
        out = output_dir / "out.webp"
        convert_single(tiny_png, out, "webp")
        tmp_files = list(output_dir.glob("*.tmp"))
        assert len(tmp_files) == 0

    def test_quality_option(self, tiny_png, output_dir):
        out = output_dir / "out.jpg"
        err = convert_single(tiny_png, out, "jpeg", quality=50)
        assert err is None
        assert out.exists()
