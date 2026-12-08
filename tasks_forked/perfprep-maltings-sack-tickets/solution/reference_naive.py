#!/usr/bin/env python3
"""Self-applying naive reference: reuse the singular sack_ticket helper."""

from pathlib import Path

FN = '''
def sack_tickets(stencils, book):
    return [sack_ticket(stencil, book) for stencil in stencils]
'''


def apply() -> None:
    path = Path("maltings/jobs.py")
    src = path.read_text()
    marker = "def sack_tickets("
    if marker in src:
        start = src.index(marker)
        rest = src[start:]
        nxt = rest.find("\ndef ", 1)
        src = src[:start] + (rest[nxt + 1:] if nxt != -1 else "")
    src = src.rstrip() + "\n\n" + FN.lstrip()
    if not src.endswith("\n"):
        src += "\n"
    path.write_text(src)


apply()
