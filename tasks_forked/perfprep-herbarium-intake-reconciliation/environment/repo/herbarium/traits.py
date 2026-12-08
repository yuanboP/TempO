"""Trait vocabulary handling.

Curators write traits in whatever words their institution uses.  Everything in
this module turns those words into the vocabulary the herbarium files under.
"""

SYNONYMS = {
    "pubescent": "hairy",
    "villous": "hairy",
    "tomentose": "hairy",
    "downy": "hairy",
    "glabrous": "smooth",
    "glabrate": "smooth",
    "caespitose": "tufted",
    "cespitose": "tufted",
    "glaucescent": "glaucous",
    "pendulous": "pendent",
    "weeping": "pendulous",
    "coriaceous": "leathery",
    "chartaceous": "papery",
}

IMPLIED = {
    "hairy": ("indumentum",),
    "leathery": ("thickened",),
    "pendent": ("drooping",),
}

_KEEP = set("abcdefghijklmnopqrstuvwxyz-")


def normalise_token(token):
    """One trait word reduced to its filing form."""
    lowered = str(token).strip().lower()
    cleaned = "".join(ch for ch in lowered if ch in _KEEP or ch == " ")
    parts = [part for part in cleaned.replace("-", " ").split() if part]
    return " ".join(parts)


def resolve(token):
    """Follow the synonym chain for a single normalised trait word."""
    current = normalise_token(token)
    seen = set()
    while current in SYNONYMS and current not in seen:
        seen.add(current)
        current = SYNONYMS[current]
    return current


def expand(tokens):
    """Every trait word a sheet files under, including implied ones."""
    out = []
    for token in tokens:
        resolved = resolve(token)
        if not resolved:
            continue
        out.append(resolved)
        for extra in IMPLIED.get(resolved, ()):
            extra_resolved = resolve(extra)
            if extra_resolved:
                out.append(extra_resolved)
    return out


def normalise_taxon(name):
    """A taxon name reduced to its filing form."""
    lowered = str(name).strip().lower()
    parts = [part.strip(".,;") for part in lowered.split()]
    return " ".join(part for part in parts if part)
