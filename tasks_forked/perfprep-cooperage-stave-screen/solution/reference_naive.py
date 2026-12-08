#!/usr/bin/env python3
from pathlib import Path

TARGET = Path("caskloft/shop.py")
MARKER = "def fitting_blanks("
IMPL = '''

def fitting_blanks(loft, order, blanks):
    return [blank for blank in blanks if blank_dresses(blank, order)]
'''


def main():
    src = TARGET.read_text()
    if "blank_dresses" not in src.split("def ")[0]:
        src = src.replace(
            "from .stave import dress_blank",
            "from .stave import blank_dresses, dress_blank",
        )
        if "blank_dresses" not in src.split("def ")[0]:
            src = "from .stave import blank_dresses\n" + src
    if MARKER in src:
        head, _mid, _tail = src.partition(MARKER)
        TARGET.write_text(head.rstrip() + IMPL)
    else:
        TARGET.write_text(src.rstrip() + IMPL)


if __name__ == "__main__":
    main()
