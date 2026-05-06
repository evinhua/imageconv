"""Ordered operation pipeline for image processing."""

from __future__ import annotations

from functools import reduce
from typing import Protocol

from PIL import Image


class Operation(Protocol):
    """Protocol for pipeline operations."""

    def __call__(self, img: Image.Image) -> Image.Image: ...


def run_pipeline(img: Image.Image, operations: list[Operation]) -> Image.Image:
    """Apply operations sequentially to an image."""
    return reduce(lambda im, op: op(im), operations, img)
