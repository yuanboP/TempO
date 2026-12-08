"""Chambers and stock pieces the studio keeps on hand."""

from .kilns import Kiln
from .wares import Ware

BISQUE_ROOM = Kiln("bisque-1", 190, 10.5, 14, "electric", 55)
SALT_KILN = Kiln("salt-2", 320, 8.0, 11, "propane", 120)
TEST_KILN = Kiln("test-3", 28, 3.2, 9, "electric", 12)

KILNS = {k.kiln_id: k for k in (BISQUE_ROOM, SALT_KILN, TEST_KILN)}

_BODIES = ("porcelain", "stoneware", "earthenware")
_GLAZES = ("celadon", "tenmoku", "matte", "bare")


def sample_wares(count):
    """A repeatable spread of pieces for trying a chamber out."""
    out = []
    for i in range(count):
        body = _BODIES[i % 3]
        glaze = _GLAZES[(i * 3) % 4]
        thickness = 4.0 + (i % 6) * 2.5
        mass = 400 + (i % 11) * 420
        out.append(Ware("w%03d" % i, body, glaze, thickness, mass))
    return tuple(out)
