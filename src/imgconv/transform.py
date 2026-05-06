"""Geometric transform operations: resize, crop, rotate, flip."""

from __future__ import annotations

from dataclasses import dataclass

from PIL import Image


@dataclass
class Resize:
    """Resize operation. Supports WxH or N% syntax."""

    width: int | None
    height: int | None
    percent: float | None = None
    keep_aspect: bool = True

    @classmethod
    def from_string(cls, value: str) -> "Resize":
        """Parse '800x600', '50%', or '800' (width only, keep aspect)."""
        value = value.strip()
        if value.endswith("%"):
            pct = float(value[:-1])
            if pct <= 0:
                raise ValueError(f"Resize percentage must be positive: {value}")
            return cls(width=None, height=None, percent=pct)
        if "x" in value.lower():
            parts = value.lower().split("x")
            w, h = int(parts[0]), int(parts[1])
            if w <= 0 or h <= 0:
                raise ValueError(f"Resize dimensions must be positive: {value}")
            return cls(width=w, height=h)
        # Single number = width, keep aspect
        w = int(value)
        if w <= 0:
            raise ValueError(f"Resize width must be positive: {value}")
        return cls(width=w, height=None)

    def __call__(self, img: Image.Image) -> Image.Image:
        if self.percent is not None:
            factor = self.percent / 100.0
            new_size = (int(img.width * factor), int(img.height * factor))
            if factor < 1.0:
                img.thumbnail(new_size, Image.LANCZOS)
                return img
            return img.resize(new_size, Image.LANCZOS)

        w = self.width or img.width
        h = self.height or img.height

        if self.keep_aspect and self.width and self.height:
            # Use thumbnail for shrinking with aspect ratio
            if w <= img.width and h <= img.height:
                img.thumbnail((w, h), Image.LANCZOS)
                return img
        return img.resize((w, h), Image.LANCZOS)


@dataclass
class Crop:
    """Crop operation with X,Y,W,H."""

    x: int
    y: int
    w: int
    h: int

    @classmethod
    def from_string(cls, value: str) -> "Crop":
        """Parse 'X,Y,W,H' string."""
        parts = [int(p.strip()) for p in value.split(",")]
        if len(parts) != 4:
            raise ValueError(f"Crop requires X,Y,W,H — got: {value}")
        x, y, w, h = parts
        if w <= 0 or h <= 0:
            raise ValueError(f"Crop dimensions must be positive: {value}")
        return cls(x=x, y=y, w=w, h=h)

    def __call__(self, img: Image.Image) -> Image.Image:
        box = (self.x, self.y, self.x + self.w, self.y + self.h)
        if box[2] > img.width or box[3] > img.height:
            raise ValueError(
                f"Crop box {box} exceeds image bounds ({img.width}x{img.height})"
            )
        return img.crop(box)


@dataclass
class Rotate:
    """Rotate operation in degrees."""

    degrees: float

    def __call__(self, img: Image.Image) -> Image.Image:
        # Use transpose for cardinal angles (lossless)
        d = self.degrees % 360
        if d == 90:
            return img.transpose(Image.ROTATE_90)
        elif d == 180:
            return img.transpose(Image.ROTATE_180)
        elif d == 270:
            return img.transpose(Image.ROTATE_270)
        return img.rotate(-self.degrees, expand=True, resample=Image.BICUBIC)


@dataclass
class Flip:
    """Flip operation: horizontal or vertical."""

    direction: str

    def __call__(self, img: Image.Image) -> Image.Image:
        if self.direction.startswith("h"):
            return img.transpose(Image.FLIP_LEFT_RIGHT)
        elif self.direction.startswith("v"):
            return img.transpose(Image.FLIP_TOP_BOTTOM)
        raise ValueError(f"Flip direction must be 'horizontal' or 'vertical', got: {self.direction}")
