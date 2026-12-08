"""Canonical forms for the free text printed on a bottle label.

Merchants write the same wine a dozen ways: accents come and go, the house
prefix is sometimes there and sometimes not, and hyphens land wherever the
label designer felt like putting them.
"""

_FOLD = {
    "\u00e0": "a", "\u00e1": "a", "\u00e2": "a", "\u00e3": "a",
    "\u00e4": "a", "\u00e5": "a",
    "\u00e8": "e", "\u00e9": "e", "\u00ea": "e", "\u00eb": "e",
    "\u00ec": "i", "\u00ed": "i", "\u00ee": "i", "\u00ef": "i",
    "\u00f2": "o", "\u00f3": "o", "\u00f4": "o", "\u00f5": "o",
    "\u00f6": "o",
    "\u00f9": "u", "\u00fa": "u", "\u00fb": "u", "\u00fc": "u",
    "\u00e7": "c", "\u00f1": "n", "\u00df": "ss",
}

_PUNCT = "-_.,;:'()[]{}/\\!?*\"`"

_HOUSE_WORDS = (
    "domaine",
    "chateau",
    "weingut",
    "winery",
    "cellars",
    "cellar",
    "estate",
    "vineyard",
    "vineyards",
    "the",
)


def normalize_label(text):
    """Fold a label fragment down to the form bottles are matched on."""
    folded = []
    for character in text.lower():
        if character in _FOLD:
            folded.append(_FOLD[character])
        elif character in _PUNCT:
            folded.append(" ")
        else:
            folded.append(character)
    words = "".join(folded).split()
    kept = [word for word in words if word not in _HOUSE_WORDS]
    if not kept:
        kept = words
    return " ".join(kept)


def looks_like_house_prefix(word):
    """True when the word is one the label folder throws away."""
    return word.lower() in _HOUSE_WORDS
