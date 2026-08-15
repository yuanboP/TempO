
"""Decoders and the pool that holds them."""


class Raster:
    """A decoded image."""

    def __init__(self, width, height, seed=0):
        self.width = width
        self.height = height
        self.seed = seed

    def __eq__(self, other):
        return (isinstance(other, Raster) and self.width == other.width
                and self.height == other.height and self.seed == other.seed)

    def __repr__(self):
        return f"Raster({self.width}x{self.height})"


class Decoder:
    """Decodes uploads and scales the decoded raster."""

    def __init__(self, index):
        self.index = index
        self.scratch = [0] * 64
        self.decodes = 0

    def decode(self, upload):
        """Decode an upload into a raster."""
        self.decodes += 1
        return Raster(upload["width"], upload["height"], upload["seed"])

    def scale(self, raster, size):
        """Scale a raster to a square of the given size."""
        return Raster(size, size, raster.seed)


class DecoderPool:
    """A pool of decoders."""

    def __init__(self, size=2):
        self.idle = [Decoder(i) for i in range(size)]
        self.busy = []
        self.allocated = size

    def checkout(self):
        """Take a decoder, allocating one if none is idle."""
        if self.idle:
            decoder = self.idle.pop()
        else:
            self.allocated += 1
            decoder = Decoder(self.allocated)
        self.busy.append(decoder)
        return decoder

    def give_back(self, decoder):
        if decoder in self.busy:
            self.busy.remove(decoder)
        self.idle.append(decoder)


class Lease:
    """A decoder held for a block of work."""

    def __init__(self, pool):
        self.pool = pool
        self.decoder = None

    def __enter__(self):
        self.decoder = self.pool.checkout()
        return self.decoder

    def __exit__(self, *exc):
        self.pool.give_back(self.decoder)
        return False
