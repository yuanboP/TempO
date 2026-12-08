"""Shade names the yard writes on tickets."""

_NAMED = {
    ("indigo", "wool"): "woad-navy",
    ("indigo", "silk"): "midnight",
    ("indigo", "linen"): "slate",
    ("indigo", "cotton"): "workshirt",
    ("madder", "wool"): "turkey-red",
    ("madder", "silk"): "rose",
    ("madder", "linen"): "brick",
    ("madder", "cotton"): "coral",
    ("weld", "wool"): "weld-gold",
    ("weld", "silk"): "primrose",
    ("weld", "linen"): "straw",
    ("weld", "cotton"): "buff",
    ("cochineal", "wool"): "crimson",
    ("cochineal", "silk"): "carmine",
    ("cochineal", "linen"): "blush",
    ("cochineal", "cotton"): "pink",
    ("logwood", "wool"): "purple-black",
    ("logwood", "silk"): "violet",
    ("logwood", "linen"): "iron-grey",
    ("logwood", "cotton"): "pewter",
}


def of(liquor, fibre):
    named = _NAMED.get((liquor.dyestuff, fibre))
    if named is not None:
        return named
    return "%s-%s" % (liquor.dyestuff, fibre)
