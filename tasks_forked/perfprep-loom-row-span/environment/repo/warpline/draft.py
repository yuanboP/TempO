"""Draft container and a couple of stock drafts."""

from dataclasses import dataclass

from .motif import Band, Pick, Repeat


@dataclass
class Draft:
    name: str
    root: object
    loom_width: int = 480


def plain_twill():
    return Draft(
        name="plain-twill",
        root=Band(
            "cloth",
            [
                Pick("selvedge-l", 4, (1, 3)),
                Repeat(
                    "field",
                    3,
                    Band(
                        "unit",
                        [
                            Pick("a", 6, (1, 2)),
                            Pick("b", 6, (2, 3)),
                            Pick("c", 6, (3, 4)),
                        ],
                    ),
                ),
                Pick("selvedge-r", 4, (2, 4)),
            ],
        ),
        loom_width=240,
    )


def broken_diamond(scale=4):
    """A wider draft with a nested repeat, used by the plotting demos."""
    unit = Band(
        "diamond",
        [
            Pick("rise-%d" % i, 3, (i % 4 + 1,))
            for i in range(4)
        ]
        + [Repeat("hem", 2, Pick("hem-pick", 2, (1, 4)))],
    )
    return Draft(
        name="broken-diamond",
        root=Band("cloth", [Repeat("panel", scale, unit), Pick("tail", 5, (4,))]),
        loom_width=960,
    )
