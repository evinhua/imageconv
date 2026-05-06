"""Image editing operations: brightness, contrast, saturation, sharpen, blur, grayscale."""

from __future__ import annotations

from dataclasses import dataclass

from PIL import Image, ImageEnhance, ImageFilter, ImageOps


@dataclass
class Brightness:
    """Adjust brightness. 1.0 = unchanged, >1 brighter, <1 darker."""

    factor: float

    def __call__(self, img: Image.Image) -> Image.Image:
        return ImageEnhance.Brightness(img).enhance(self.factor)


@dataclass
class Contrast:
    """Adjust contrast. 1.0 = unchanged."""

    factor: float

    def __call__(self, img: Image.Image) -> Image.Image:
        return ImageEnhance.Contrast(img).enhance(self.factor)


@dataclass
class Saturation:
    """Adjust color saturation. 1.0 = unchanged, 0 = grayscale."""

    factor: float

    def __call__(self, img: Image.Image) -> Image.Image:
        return ImageEnhance.Color(img).enhance(self.factor)


@dataclass
class Sharpen:
    """Apply UnsharpMask sharpening with sensible defaults."""

    radius: float = 2.0
    percent: int = 150
    threshold: int = 3

    def __call__(self, img: Image.Image) -> Image.Image:
        return img.filter(ImageFilter.UnsharpMask(self.radius, self.percent, self.threshold))


@dataclass
class Blur:
    """Apply Gaussian blur with given radius."""

    radius: float

    def __call__(self, img: Image.Image) -> Image.Image:
        if self.radius <= 0:
            raise ValueError(f"Blur radius must be positive, got: {self.radius}")
        return img.filter(ImageFilter.GaussianBlur(self.radius))


@dataclass
class Grayscale:
    """Convert image to grayscale."""

    def __call__(self, img: Image.Image) -> Image.Image:
        return ImageOps.grayscale(img).convert("RGB")
