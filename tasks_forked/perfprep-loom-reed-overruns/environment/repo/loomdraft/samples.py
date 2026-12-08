"""A couple of drafts to try the compiler on."""

from .blocks import Block, Draft


def stripe(name, threads, shafts, repeat=1):
    return Block(name, threads=threads, shafts=shafts, repeat=repeat)


def twill_sampler():
    border = Block(
        "border",
        repeat=2,
        children=(
            stripe("edge", 4, (1, 2)),
            stripe("fill", 6, (3, 4)),
        ),
    )
    field = Block(
        "field",
        repeat=3,
        children=(
            stripe("ground", 12, (1, 3)),
            stripe("accent", 3, (2, 4), repeat=2),
        ),
    )
    root = Block("sampler", children=(border, field, stripe("selvage", 8, (1, 4))))
    return Draft("twill sampler", root)


def plain_band():
    root = Block("band", children=(stripe("warp", 20, (1, 2), repeat=2),))
    return Draft("plain band", root)
