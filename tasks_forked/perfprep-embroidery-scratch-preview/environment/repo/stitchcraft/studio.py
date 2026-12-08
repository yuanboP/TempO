"""Front end used by the pattern editor and the batch exporter."""

from dataclasses import dataclass

from .compiler import compile_source
from .hoops import DEFAULT_HOOP


@dataclass(frozen=True)
class Placement:
    x: int = 0
    y: int = 0
    mirror: bool = False


@dataclass(frozen=True)
class Preview:
    bounds: tuple
    stitches: int
    threads: tuple
    digest: str


def check_source(source):
    """Reject source before it is handed to a library."""
    compile_source(source)
    return True


def _place(program, placement):
    left, bottom, right, top = program.bounds
    if placement.mirror:
        left, right = -right, -left
    return (
        left + placement.x,
        bottom + placement.y,
        right + placement.x,
        top + placement.y,
    )


class StitchStudio:
    """Everything the editor asks about a pattern it can name."""

    def __init__(self, library, hoop=DEFAULT_HOOP):
        self.library = library
        self.hoop = hoop

    def preview(self, name, placement=Placement()):
        program = self.library.program(name)
        return Preview(
            _place(program, placement),
            len(program.stitches),
            program.threads,
            program.digest,
        )

    def stitch_count(self, name):
        return len(self.library.program(name).stitches)

    def thread_order(self, name):
        return self.library.program(name).threads

    def travel(self, name):
        return self.library.program(name).travel

    def hoop_report(self, name, placement=Placement(), hoop=None):
        hoop = hoop or self.hoop
        left, bottom, right, top = _place(self.library.program(name), placement)
        width = right - left
        height = top - bottom
        return {
            "hoop": hoop.name,
            "width": width,
            "height": height,
            "fits": width <= hoop.width and height <= hoop.height,
        }

    def export(self, names, placement=Placement()):
        return [self.preview(name, placement) for name in names]
