from pathlib import Path

Path("hawser/returns.py").write_text(
    '''"""Coils sent back from the chandler, waiting for another pass on the walk."""

from .book import LayBook
from .canvas import check_grade
from .types import Yarn


class ReturnBin:
    def __init__(self):
        self._log = []

    def accept(self, yarn, reason):
        if not isinstance(yarn, Yarn):
            raise TypeError("accept expects a Yarn")
        text = str(reason).strip()
        if not text:
            raise ValueError("reason is required")
        self._log.append((yarn, text))
        return len(self._log)

    def waiting(self):
        return list(self._log)

    def pull(self, tag):
        kept = []
        taken = None
        for yarn, reason in self._log:
            if taken is None and yarn.tag == tag:
                taken = (yarn, reason)
            else:
                kept.append((yarn, reason))
        self._log = kept
        return taken

    def clear(self):
        self._log.clear()


def parcel_returns(yarns, canvas, lay="right"):
    check_grade(canvas)
    book = LayBook(lay=lay)
    for yarn in yarns:
        book.add(
            Yarn(
                tag=yarn.tag,
                fibre=yarn.fibre,
                denier=yarn.denier,
                wrap=canvas,
            )
        )
    return book.close()
'''
)
