"""Reduce a free-text answer to the canonical string the codebook indexes on."""

_TRAILING_MARKS = " \t\r\n.,;:!?\"'()[]{}"

_FILLERS = (
    "i think",
    "i guess",
    "i would say",
    "probably",
    "kind of",
    "sort of",
    "maybe",
    "well",
)

_CONTRACTIONS = {
    "don't": "do not",
    "doesn't": "does not",
    "didn't": "did not",
    "won't": "will not",
    "can't": "cannot",
    "isn't": "is not",
    "wasn't": "was not",
    "it's": "it is",
    "that's": "that is",
}

_SPELLINGS = {
    "colour": "color",
    "favourite": "favorite",
    "organisation": "organization",
    "recognise": "recognize",
    "travelling": "traveling",
    "cancelled": "canceled",
    "programme": "program",
}


def _tokens(text):
    parts = []
    for chunk in text.split():
        chunk = chunk.strip(_TRAILING_MARKS)
        if chunk:
            parts.append(chunk)
    return parts


def _drop_fillers(text):
    for filler in _FILLERS:
        while True:
            head = filler + " "
            if text.startswith(head):
                text = text[len(head):]
                continue
            tail = " " + filler
            if text.endswith(tail):
                text = text[: -len(tail)]
                continue
            middle = " " + filler + " "
            if middle in text:
                text = text.replace(middle, " ")
                continue
            break
    return text


def _expand(tokens):
    out = []
    for token in tokens:
        expanded = _CONTRACTIONS.get(token)
        if expanded is not None:
            out.extend(expanded.split())
        else:
            out.append(_SPELLINGS.get(token, token))
    return out


def canonicalize(raw):
    """Return the canonical form of one free-text answer."""
    text = str(raw).lower()
    text = " ".join(_tokens(text))
    previous = None
    while previous != text:
        previous = text
        text = _drop_fillers(text)
        text = " ".join(_expand(_tokens(text)))
    if not text:
        return "(blank)"
    return text
