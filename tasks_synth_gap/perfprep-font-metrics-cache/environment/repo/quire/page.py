"""Page geometry."""

PAGE_SIZES = {
    "a4": (595.28, 841.89),
    "letter": (612.0, 792.0),
    "legal": (612.0, 1008.0),
}


class Page:
    """A page with uniform margins."""

    def __init__(self, size="a4", margin=72.0):
        self.width, self.height = PAGE_SIZES[size]
        self.margin = margin

    @property
    def content_width(self):
        return self.width - 2 * self.margin

    @property
    def content_height(self):
        return self.height - 2 * self.margin

    def content_box(self):
        """Return (left, bottom, right, top) of the content area."""
        return (
            self.margin,
            self.margin,
            self.width - self.margin,
            self.height - self.margin,
        )
