"""Shared test fixtures."""

import pytest
from PIL import Image


@pytest.fixture
def tiny_png(tmp_path):
    """Create a 10x10 RGB PNG test image."""
    img = Image.new("RGB", (10, 10), color=(255, 0, 0))
    path = tmp_path / "test.png"
    img.save(path)
    return path


@pytest.fixture
def tiny_rgba(tmp_path):
    """Create a 10x10 RGBA PNG test image."""
    img = Image.new("RGBA", (10, 10), color=(255, 0, 0, 128))
    path = tmp_path / "test_rgba.png"
    img.save(path)
    return path


@pytest.fixture
def tiny_jpeg(tmp_path):
    """Create a 10x10 RGB JPEG test image."""
    img = Image.new("RGB", (10, 10), color=(0, 255, 0))
    path = tmp_path / "test.jpg"
    img.save(path, "JPEG")
    return path


@pytest.fixture
def large_img(tmp_path):
    """Create a 100x80 RGB image for transform tests."""
    img = Image.new("RGB", (100, 80), color=(0, 0, 255))
    path = tmp_path / "large.png"
    img.save(path)
    return path


@pytest.fixture
def output_dir(tmp_path):
    """Create an output directory."""
    out = tmp_path / "output"
    out.mkdir()
    return out
