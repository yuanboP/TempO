"""Which greige a dye klass will take."""

GREIGE_FOR_KLASS = {
    "reactive": frozenset({"cotton", "linen", "viscose"}),
    "sulfur": frozenset({"cotton"}),
    "vat": frozenset({"cotton", "linen"}),
    "mordant": frozenset({"wool", "silk"}),
    "direct": frozenset({"cotton", "linen", "viscose"}),
}


def greige_takes(klass: str, greige: str) -> bool:
    allowed = GREIGE_FOR_KLASS.get(klass)
    if allowed is None:
        return False
    return greige in allowed
