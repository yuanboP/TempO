#!/usr/bin/env python3
"""Apply the pass_craft-per-member pass_tow implementation."""

from pathlib import Path

MARKER = "def pass_tow("

IMPL = '''

def pass_tow(yard, chamber_id, tow):
    """Send every craft on a tow, one pass_craft at a time."""
    tickets = []
    for craft in tow.crafts:
        tickets.append(pass_craft(yard, chamber_id, craft))
    return tickets
'''


def _strip_existing(text):
    idx = text.find(MARKER)
    if idx == -1:
        return text.rstrip() + "\n"
    return text[:idx].rstrip() + "\n"


def main():
    path = Path("canal/lockage.py")
    text = _strip_existing(path.read_text())
    path.write_text(text + IMPL)


if __name__ == "__main__":
    main()
