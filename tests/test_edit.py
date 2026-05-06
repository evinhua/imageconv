"""Tests for edit module."""

import pytest
from PIL import Image

from imgconv.edit import Brightness, Contrast, Saturation, Sharpen, EdgeSharpen, Blur, Grayscale


@pytest.fixture
def rgb_img():
    return Image.new("RGB", (20, 20), (128, 128, 128))


class TestBrightness:
    def test_brighter(self, rgb_img):
        result = Brightness(1.5)(rgb_img)
        assert result.size == rgb_img.size

    def test_darker(self, rgb_img):
        result = Brightness(0.5)(rgb_img)
        assert result.size == rgb_img.size

    def test_unchanged(self, rgb_img):
        result = Brightness(1.0)(rgb_img)
        assert list(result.getdata()) == list(rgb_img.getdata())


class TestContrast:
    def test_increase(self, rgb_img):
        result = Contrast(1.5)(rgb_img)
        assert result.mode == "RGB"


class TestSaturation:
    def test_desaturate(self, rgb_img):
        result = Saturation(0.0)(rgb_img)
        assert result.mode == "RGB"


class TestSharpen:
    def test_default(self, rgb_img):
        result = Sharpen()(rgb_img)
        assert result.size == rgb_img.size


class TestBlur:
    def test_valid_radius(self, rgb_img):
        result = Blur(2.0)(rgb_img)
        assert result.size == rgb_img.size

    def test_invalid_radius(self, rgb_img):
        with pytest.raises(ValueError):
            Blur(0)(rgb_img)


class TestEdgeSharpen:
    def test_default_level(self, rgb_img):
        result = EdgeSharpen()(rgb_img)
        assert result.size == rgb_img.size
        assert result.mode == "RGB"

    def test_custom_level(self, rgb_img):
        result = EdgeSharpen(level=4)(rgb_img)
        assert result.size == rgb_img.size


class TestGrayscale:
    def test_converts_to_rgb(self, rgb_img):
        result = Grayscale()(rgb_img)
        # Should be back to RGB for JPEG compatibility
        assert result.mode == "RGB"
