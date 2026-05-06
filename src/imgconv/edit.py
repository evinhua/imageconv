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
class EdgeSharpen:
    """Prepare image for clean SVG tracing: denoise + increase contrast + posterize.

    The level controls color quantization (2-8). Lower = fewer colors = cleaner edges.
    """

    level: int = 6

    def __call__(self, img: Image.Image) -> Image.Image:
        # Median filter removes noise while keeping edges intact
        img = img.filter(ImageFilter.MedianFilter(size=3))
        # Boost contrast to make edges more distinct
        img = ImageEnhance.Contrast(img).enhance(1.5)
        # Posterize reduces color bands, giving the tracer cleaner regions
        img = ImageOps.posterize(img.convert("RGB"), max(2, min(8, self.level)))
        return img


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
