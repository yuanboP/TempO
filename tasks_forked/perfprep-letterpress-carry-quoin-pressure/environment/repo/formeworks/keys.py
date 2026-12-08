"""Key folding for chase furniture.

Sort keys are typed by hand into the composing-room ledger, so the same sort
turns up as "Head Rule", "head-rule" and "HEAD_RULE" depending on who wrote
the docket.  Everything downstream compares folded keys, never raw ones.
"""

LIGATURES = {
    "æ": "ae",
    "œ": "oe",
    "ß": "ss",
    "ﬁ": "fi",
    "ﬂ": "fl",
    "é": "e",
    "è": "e",
    "ü": "u",
    "ö": "o",
    "ä": "a",
}

SEPARATORS = " -_/.,\t"

NOISE = ("the ", "a ", "an ")


def fold(raw):
    """Fold a raw docket key down to its canonical composing-room form."""
    text = str(raw).strip().lower()
    for word in NOISE:
        while text.startswith(word):
            text = text[len(word):]
    pieces = []
    for ch in text:
        if ch in LIGATURES:
            pieces.append(LIGATURES[ch])
        elif ch.isalnum():
            pieces.append(ch)
        elif ch in SEPARATORS:
            pieces.append("/")
    folded = "".join(pieces)
    while "//" in folded:
        folded = folded.replace("//", "/")
    folded = folded.strip("/")
    parts = folded.split("/")
    trimmed = []
    for part in parts:
        while len(part) > 1 and part[0] == "0":
            part = part[1:]
        trimmed.append(part)
    return "/".join(trimmed)


def same_key(left, right):
    """True when two raw docket keys name the same sort."""
    return fold(left) == fold(right)


def folded_all(raws):
    return [fold(raw) for raw in raws]
