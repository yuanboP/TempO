
"""Careful reference: one composed stack per profile, the way post_run does."""

import pathlib

SRC = pathlib.Path("daybook/report.py")

ADDITION = '''

def review_batch(entries):
    """Every entry with its verdict, in order."""
    from .vetting import stack_for

    out = []
    for entry in entries:
        stack = stack_for(entry.profile)
        try:
            stack(entry)
        except RejectedEntry as exc:
            out.append((entry.id, str(exc)))
        else:
            out.append((entry.id, True))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
