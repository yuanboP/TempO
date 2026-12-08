"""Cut-sheet source text and the structures it scans into.

A cut sheet is the shop-floor description of one fabric pattern.  It is plain
text so that it can be typed at a terminal next to the cutting table::

    selvage 12
    piece panel 620 x 1800 qty 4
    piece gusset 180 x 240 qty 6
    group shell panel gusset
    repeat shell 3

Directives are order sensitive: a ``group`` may only name pieces that have
already been declared, and a ``repeat`` may only name a declared group.
"""

from dataclasses import dataclass


class CutsheetError(ValueError):
    """Raised when a cut sheet cannot be scanned into a :class:`Sheet`."""


@dataclass(frozen=True)
class Piece:
    name: str
    width_mm: int
    length_mm: int
    qty: int


@dataclass(frozen=True)
class Sheet:
    selvage_mm: int
    pieces: tuple

    def piece(self, name):
        for piece in self.pieces:
            if piece.name == name:
                return piece
        raise CutsheetError("no piece named " + name)


_WORD_BREAK = " \t\r"


def _scan_words(line):
    """Split a directive line into words, dropping trailing comments."""
    words = []
    current = []
    for ch in line:
        if ch == "#":
            break
        if ch in _WORD_BREAK:
            if current:
                words.append("".join(current))
                current = []
            continue
        current.append(ch)
    if current:
        words.append("".join(current))
    return words


def _as_count(word, lineno, what):
    digits = []
    for ch in word:
        if ch < "0" or ch > "9":
            raise CutsheetError("line %d: %s must be a whole number" % (lineno, what))
        digits.append(ch)
    if not digits:
        raise CutsheetError("line %d: %s is missing" % (lineno, what))
    value = 0
    for ch in digits:
        value = value * 10 + (ord(ch) - 48)
    if value <= 0:
        raise CutsheetError("line %d: %s must be positive" % (lineno, what))
    return value


def parse_cutsheet(source):
    """Scan *source* and return the :class:`Sheet` it describes."""
    selvage_mm = None
    order = []
    pieces = {}
    groups = {}

    for lineno, line in enumerate(source.splitlines(), start=1):
        words = _scan_words(line)
        if not words:
            continue
        head = words[0]
        rest = words[1:]

        if head == "selvage":
            if len(rest) != 1:
                raise CutsheetError("line %d: selvage takes one width" % lineno)
            if selvage_mm is not None:
                raise CutsheetError("line %d: selvage declared twice" % lineno)
            selvage_mm = _as_count(rest[0], lineno, "selvage")

        elif head == "piece":
            if len(rest) != 6 or rest[2] != "x" or rest[4] != "qty":
                raise CutsheetError(
                    "line %d: expected: piece NAME W x L qty N" % lineno
                )
            name = rest[0]
            if name in pieces:
                raise CutsheetError("line %d: piece %s declared twice" % (lineno, name))
            pieces[name] = {
                "width_mm": _as_count(rest[1], lineno, "width"),
                "length_mm": _as_count(rest[3], lineno, "length"),
                "qty": _as_count(rest[5], lineno, "quantity"),
            }
            order.append(name)

        elif head == "group":
            if len(rest) < 2:
                raise CutsheetError("line %d: group needs a name and a member" % lineno)
            name = rest[0]
            if name in groups:
                raise CutsheetError("line %d: group %s declared twice" % (lineno, name))
            members = []
            for member in rest[1:]:
                if member not in pieces:
                    raise CutsheetError(
                        "line %d: group %s names unknown piece %s"
                        % (lineno, name, member)
                    )
                members.append(member)
            groups[name] = members

        elif head == "repeat":
            if len(rest) != 2:
                raise CutsheetError("line %d: repeat needs a group and a count" % lineno)
            name = rest[0]
            if name not in groups:
                raise CutsheetError("line %d: unknown group %s" % (lineno, name))
            times = _as_count(rest[1], lineno, "repeat count")
            for member in groups[name]:
                base = pieces[member]["qty"]
                total = 0
                for _ in range(times):
                    total += base
                pieces[member]["qty"] = total

        else:
            raise CutsheetError("line %d: unknown directive %s" % (lineno, head))

    if selvage_mm is None:
        raise CutsheetError("cut sheet does not declare a selvage")
    if not order:
        raise CutsheetError("cut sheet declares no pieces")

    scanned = []
    for name in order:
        body = pieces[name]
        scanned.append(
            Piece(
                name=name,
                width_mm=body["width_mm"],
                length_mm=body["length_mm"],
                qty=body["qty"],
            )
        )
    return Sheet(selvage_mm=selvage_mm, pieces=tuple(scanned))
