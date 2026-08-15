"""Thumbnail generation."""

from .image import Image
from .pool import scratch
from .resample import reduce_into


def fit(image, size):
    """Return the (width, height) of a thumbnail whose longest side is size."""
    if size < 1:
        raise ValueError("size must be positive")
    if image.width >= image.height:
        return size, max(1, image.height * size // image.width)
    return max(1, image.width * size // image.height), size


def shrink(image, size):
    """Shrink image so its longest side equals size."""
    tw, th = fit(image, size)
    buf = scratch.checkout(tw * th)
    try:
        reduce_into(image, tw, th, buf)
        return Image(tw, th, bytes(buf[:tw * th]))
    finally:
        scratch.restore(buf)
