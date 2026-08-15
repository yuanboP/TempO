
"""The service."""

from .pool import DecoderPool, Lease


class ImageService:
    """Decodes and scales uploads."""

    def __init__(self, pool=None):
        self.pool = pool or DecoderPool()

    def resize(self, upload, size):
        """Decode an upload and scale it to one size."""
        decoder = self.pool.checkout()
        try:
            return decoder.scale(decoder.decode(upload), size)
        finally:
            self.pool.give_back(decoder)

    def session(self):
        """Hold one decoder for a block of work."""
        return Lease(self.pool)

    def dimensions(self, upload):
        """The size an upload decodes to."""
        with self.session() as decoder:
            raster = decoder.decode(upload)
            return (raster.width, raster.height)
