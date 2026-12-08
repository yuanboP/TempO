#!/usr/bin/env python3
"""Apply the retain-based pass_tow implementation."""

from pathlib import Path

MARKER = "def pass_tow("

IMPL = '''

def pass_tow(yard, chamber_id, tow):
    """Send every craft on a tow through one held chamber."""
    opened = yard.retain(chamber_id)
    try:
        tickets = []
        for craft in tow.crafts:
            tickets.append(opened.accept(craft))
        return tickets
    finally:
        yard.release(opened)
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
