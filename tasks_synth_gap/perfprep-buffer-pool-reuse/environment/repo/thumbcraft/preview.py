"""Rolling preview strip for an editing session."""

from .image import Image
from .pool import scratch
from .resample import reduce_into
from .thumbs import fit


class PreviewBuilder:
    """Accumulates reduced frames into a horizontal strip."""

    def __init__(self, size):
        if size < 1:
            raise ValueError("size must be positive")
        self._size = size
        self._frames = []
        self._buf = scratch.checkout(size * size)

    def add(self, image):
        tw, th = fit(image, self._size)
        reduce_into(image, tw, th, self._buf)
        self._frames.append(Image(tw, th, bytes(self._buf[:tw * th])))

    def strip(self):
        if not self._frames:
            return Image(0, 0, b"")
        width = sum(f.width for f in self._frames)
        height = max(f.height for f in self._frames)
        sheet = bytearray(width * height)
        left = 0
        for f in self._frames:
            for y in range(f.height):
                start = y * width + left
                sheet[start:start + f.width] = f.pixels[y * f.width:(y + 1) * f.width]
            left += f.width
        return Image(width, height, bytes(sheet))

    def close(self):
        if self._buf is not None:
            scratch.restore(self._buf)
            self._buf = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False
