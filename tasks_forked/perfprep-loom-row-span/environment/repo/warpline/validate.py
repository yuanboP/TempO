"""Pre-flight checks run before a draft reaches the loom."""

from .metrics import ends_of
from .motif import Band, Pick, Repeat


class DraftError(Exception):
    pass


def check_fits(draft):
    """The whole cloth must fit between the temples."""
    width = ends_of(draft.root)
    if width > draft.loom_width:
        raise DraftError(
            "%s needs %d ends, loom holds %d" % (draft.name, width, draft.loom_width)
        )
    return width


def check_shafts(draft, shaft_count=8):
    from .motif import walk

    for block in walk(draft.root):
        if isinstance(block, Pick):
            for shaft in block.shafts:
                if shaft < 1 or shaft > shaft_count:
                    raise DraftError("%s uses shaft %d" % (block.tag, shaft))
    return True


def check_repeats(draft):
    from .motif import walk

    for block in walk(draft.root):
        if isinstance(block, Repeat) and block.count < 1:
            raise DraftError("%s repeats %d times" % (block.tag, block.count))
    return True


def preflight(draft):
    check_fits(draft)
    check_shafts(draft)
    check_repeats(draft)
    return True
