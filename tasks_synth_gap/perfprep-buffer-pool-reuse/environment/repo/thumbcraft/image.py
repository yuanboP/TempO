"""Grayscale image container."""


class Image:
    """A grayscale image stored as a flat row-major byte string."""

    def __init__(self, width, height, pixels):
        if width < 0 or height < 0:
            raise ValueError("dimensions must be non-negative")
        if len(pixels) != width * height:
            raise ValueError("pixel count does not match dimensions")
        self.width = width
        self.height = height
        self.pixels = bytes(pixels)

    def pixel(self, x, y):
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise IndexError("pixel out of range")
        return self.pixels[y * self.width + x]

    def __eq__(self, other):
        return (isinstance(other, Image)
                and self.width == other.width
                and self.height == other.height
                and self.pixels == other.pixels)

    def __repr__(self):
        return "Image(%dx%d)" % (self.width, self.height)
