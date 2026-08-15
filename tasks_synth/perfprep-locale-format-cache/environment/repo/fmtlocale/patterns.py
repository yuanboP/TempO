
"""Compiling a formatter."""

from .locales import rules_for


class UnknownKind(ValueError):
    """Raised for a kind this package cannot format."""


KINDS = ("number", "currency", "percent", "bytes", "ratio", "plain")


def compile_pattern(locale, kind):
    """Build the formatter for this locale and kind."""
    if kind not in KINDS:
        raise UnknownKind(kind)
    rules = rules_for(locale)

    def group(value):
        whole, _, frac = f"{float(value):.2f}".partition(".")
        sign, digits = ("-", whole[1:]) if whole.startswith("-") else ("", whole)
        parts = []
        while len(digits) > 3:
            parts.insert(0, digits[-3:])
            digits = digits[:-3]
        parts.insert(0, digits)
        return sign + rules["group"].join(parts) + rules["decimal"] + frac

    if kind == "number":
        return group
    if kind == "currency":
        if rules["currency_first"]:
            return lambda v: rules["currency"] + group(v)
        return lambda v: group(v) + " " + rules["currency"]
    if kind == "percent":
        return lambda v: group(float(v) * 100) + rules["percent"]
    if kind == "ratio":
        return lambda v: group(v).rstrip("0").rstrip(rules["decimal"]) or "0"
    if kind == "bytes":

        def as_bytes(value):
            size = float(value)
            for unit in rules["units"]:
                if size < 1024 or unit == rules["units"][-1]:
                    return group(size) + " " + unit
                size /= 1024
            return group(size)

        return as_bytes
    return lambda v: str(v)
