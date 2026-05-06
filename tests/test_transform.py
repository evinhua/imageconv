"""Tests for transform module."""

import pytest
from PIL import Image

from imgconv.transform import Resize, Crop, Rotate, Flip


class TestResize:
    def test_exact_dimensions(self, large_img):
        img = Image.open(large_img)
        result = Resize(width=50, height=40).__call__(img)
        assert result.size == (50, 40)

    def test_percentage(self, large_img):
        img = Image.open(large_img)
        result = Resize.from_string("50%")(img)
        assert result.size == (50, 40)

    def test_from_string_wxh(self):
        r = Resize.from_string("800x600")
        assert r.width == 800 and r.height == 600

    def test_from_string_percent(self):
        r = Resize.from_string("25%")
        assert r.percent == 25.0

    def test_invalid_zero(self):
        with pytest.raises(ValueError):
            Resize.from_string("0%")

    def test_invalid_negative(self):
        with pytest.raises(ValueError):
            Resize.from_string("-10x20")


class TestCrop:
    def test_valid_crop(self, large_img):
        img = Image.open(large_img)
        result = Crop(x=10, y=10, w=50, h=40)(img)
        assert result.size == (50, 40)

    def test_from_string(self):
        c = Crop.from_string("10,20,30,40")
        assert c.x == 10 and c.y == 20 and c.w == 30 and c.h == 40

    def test_out_of_bounds(self, large_img):
        img = Image.open(large_img)
        with pytest.raises(ValueError, match="exceeds image bounds"):
            Crop(x=0, y=0, w=200, h=200)(img)

    def test_invalid_format(self):
        with pytest.raises(ValueError):
            Crop.from_string("10,20,30")


class TestRotate:
    def test_90(self, large_img):
        img = Image.open(large_img)  # 100x80
        result = Rotate(90)(img)
        assert result.size == (80, 100)

    def test_180(self, large_img):
        img = Image.open(large_img)
        result = Rotate(180)(img)
        assert result.size == (100, 80)

    def test_270(self, large_img):
        img = Image.open(large_img)
        result = Rotate(270)(img)
        assert result.size == (80, 100)

    def test_arbitrary(self, large_img):
        img = Image.open(large_img)
        result = Rotate(45)(img)
        # Expanded, so larger than original
        assert result.width > 100


class TestFlip:
    def test_horizontal(self, large_img):
        img = Image.open(large_img)
        result = Flip("horizontal")(img)
        assert result.size == img.size

    def test_vertical(self, large_img):
        img = Image.open(large_img)
        result = Flip("vertical")(img)
        assert result.size == img.size

    def test_invalid(self, large_img):
        img = Image.open(large_img)
        with pytest.raises(ValueError):
            Flip("diagonal")(img)
