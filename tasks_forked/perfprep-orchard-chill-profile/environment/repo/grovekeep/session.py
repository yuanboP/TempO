"""The working handle a grove operator holds for a district."""

from .mirror import CatalogueMirror


class GroveSession:
    """Binds a catalogue link, a mirror of it, and the planted blocks."""

    def __init__(self, link, blocks):
        self.link = link
        self.blocks = list(blocks)
        self.mirror = CatalogueMirror()
        self.mirror.sync(self.link)

    def refresh(self):
        """Take the catalogue manifest again."""
        return self.mirror.sync(self.link)

    def block(self, block_id):
        for block in self.blocks:
            if block.block_id == block_id:
                return block
        return None
