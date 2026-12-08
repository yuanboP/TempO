"""Reference solution (naive but correct). Run with python3 from the repo root."""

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

COMPILER_OLD = '''        shafts=tuple(getattr(block, "shafts", ())),
    )
'''
COMPILER_NEW = '''        shafts=tuple(getattr(block, "shafts", ())),
        span=ends_of(block),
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
patch(os.path.join(root, "warpline", "compiler.py"), [(COMPILER_OLD, COMPILER_NEW)])
print("naive applied")
