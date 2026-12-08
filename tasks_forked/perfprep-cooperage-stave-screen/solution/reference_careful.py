#!/usr/bin/env python3
from pathlib import Path

TARGET = Path("caskloft/shop.py")
MARKER = "def fitting_blanks("
IMPL = '''

def fitting_blanks(loft, order, blanks):
    form = loft.form_for(order)
    kept = []
    for blank in blanks:
        dressing = dress_blank(form, blank)
        if dressing.accepted:
            kept.append(blank)
    return kept
'''


def main():
    src = TARGET.read_text()
    if MARKER in src:
        head, _mid, tail_src = src.partition(MARKER)
        # drop the previous definition through end of file
        TARGET.write_text(head.rstrip() + IMPL)
    else:
        TARGET.write_text(src.rstrip() + IMPL)


if __name__ == "__main__":
    main()
