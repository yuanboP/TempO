"""Published dimensions for the office's flight."""

from canal.types import ChamberSpec


def standard_flight():
    return [
        ChamberSpec("rise-1", depth=2.4, rise=2.1, length=22.0, beam=5.2),
        ChamberSpec("rise-2", depth=2.6, rise=2.4, length=22.0, beam=5.2),
        ChamberSpec("rise-3", depth=3.0, rise=2.8, length=30.0, beam=6.0),
        ChamberSpec("side-pound", depth=1.8, rise=1.2, length=16.0, beam=4.0),
    ]


def hopper_template(craft_id):
    """Empty hopper used on the side pound shuttle."""
    from canal.types import Craft

    return Craft(craft_id, length=9.0, beam=3.1, draught=0.8)
