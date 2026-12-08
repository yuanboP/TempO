"""Canonical appellation keys.

Descriptors reach us from a dozen import sheets with inconsistent spelling,
punctuation and abbreviation.  Everything downstream works from an
:class:`AppellationIndex`: it carries one code per bottle position and one
canonical label per code.
"""

from __future__ import annotations

from dataclasses import dataclass

#: Abbreviations that show up in hand-typed sheets.
SYNONYMS = {
    "st": "saint",
    "ste": "sainte",
    "mt": "mont",
    "dom": "domaine",
    "chat": "chateau",
    "vge": "village",
    "vges": "villages",
}

_SEPARATORS = "-_/\\"
_PUNCT = "'`\".,;:()[]!?"


def normalise(text):
    """Fold one descriptor fragment down to comparable words."""
    lowered = text.lower()
    cleaned = []
    for ch in lowered:
        if ch in _PUNCT:
            continue
        cleaned.append(" " if ch in _SEPARATORS else ch)
    words = ["".join(cleaned).split()]
    return " ".join(SYNONYMS.get(w, w) for w in words[0])


def descriptor(bottle):
    """The raw key a bottle sorts under, before codes are assigned."""
    return normalise(bottle.region) + "|" + normalise(bottle.commune)


def _titlecase(raw):
    parts = [p for p in raw.split("|") if p]
    return " / ".join(" ".join(w.capitalize() for w in p.split()) for p in parts)


def _collate(descriptors):
    """Assign codes to a batch of raw descriptors.

    Returns ``(codes, labels)`` where ``codes`` maps a raw descriptor onto its
    integer code and ``labels`` is the canonical label for each code, in code
    order.
    """
    canonical = {}
    for raw in descriptors:
        if raw not in canonical:
            canonical[raw] = _titlecase(raw)
    ordered = sorted(canonical)
    codes = {}
    labels = []
    for code, raw in enumerate(ordered):
        codes[raw] = code
        labels.append(canonical[raw])
    return codes, labels


@dataclass(frozen=True)
class AppellationIndex:
    """Codes for a batch of bottles plus the label each code stands for."""

    codes: tuple
    labels: tuple

    def groups(self):
        """Map each code onto the positions that carry it."""
        out = {}
        for position, code in enumerate(self.codes):
            out.setdefault(code, []).append(position)
        return out

    def distinct(self):
        return len(self.labels)


def build_index(bottles):
    """Index a batch of bottles by appellation."""
    raws = [descriptor(b) for b in bottles]
    codes, labels = _collate(raws)
    return AppellationIndex(tuple(codes[r] for r in raws), tuple(labels))


def appellation_of(bottle):
    """Canonical appellation label for one bottle."""
    return build_index([bottle]).labels[0]
