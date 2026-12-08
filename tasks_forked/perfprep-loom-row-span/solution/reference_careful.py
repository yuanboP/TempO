"""Reference solution (careful). Run with python3 from the repo root."""

import io
import os

CARDS_OLD = '''    tag: str
    shaft: int
    offset: int
    shafts: Tuple[int, ...] = ()
'''
CARDS_NEW = '''    tag: str
    shaft: int
    offset: int
    shafts: Tuple[int, ...] = ()
    span: int = 0
'''

COMPILER_OLD = '''def _card_row(block, shaft, offset):
    return CardRow(
        tag=block.tag,
        shaft=shaft,
        offset=offset,
        shafts=tuple(getattr(block, "shafts", ())),
    )
'''
COMPILER_NEW = '''def _card_row(block, shaft, offset, ctx):
    return CardRow(
        tag=block.tag,
        shaft=shaft,
        offset=offset,
        shafts=tuple(getattr(block, "shafts", ())),
        span=ctx.ends(block),
    )
'''


def patch(path, pairs):
    with io.open(path, encoding="utf-8") as fh:
        text = fh.read()
    for old, new in pairs:
        assert old in text, (path, old[:40])
        text = text.replace(old, new)
    with io.open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


root = os.path.dirname(os.path.abspath(__file__))
patch(os.path.join(root, "warpline", "cards.py"), [(CARDS_OLD, CARDS_NEW)])
patch(
    os.path.join(root, "warpline", "compiler.py"),
    [
        (COMPILER_OLD, COMPILER_NEW),
        (
            "        rows.append(_card_row(block, shaft, offset))\n        return\n",
            "        rows.append(_card_row(block, shaft, offset, ctx))\n        return\n",
        ),
        (
            "        rows.append(_card_row(block, shaft, offset))\n        cursor = offset\n",
            "        rows.append(_card_row(block, shaft, offset, ctx))\n        cursor = offset\n",
        ),
    ],
)
print("careful applied")
