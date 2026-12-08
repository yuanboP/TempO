"""Channel locators.

Gate cards in the field carry a channel locator in its compact written form,
e.g. ``H3.NORTH/lat-7/gate-12#c4f1``.  Everything downstream of intake works
with the :class:`Locator` value instead of the text.
"""

from dataclasses import dataclass

_HEX = "0123456789abcdef"

SERVICE_CLASSES = {
    "c": "continuous",
    "r": "rotational",
    "d": "demand",
}


class LocatorError(ValueError):
    """Raised when a written locator cannot be read back."""


def _fold(body):
    acc = 0
    for round_ in range(3):
        for index, char in enumerate(body):
            acc = (acc * 33 + ord(char) + index + round_) & 0xFFF
        acc = ((acc << 5) | (acc >> 7)) & 0xFFF
    return format(acc, "03x")


@dataclass(frozen=True)
class Locator:
    district: str
    branch: str
    lateral: int
    gate: int
    service_class: str
    check: str

    @classmethod
    def from_text(cls, text):
        raw = str(text).strip()
        if "#" not in raw:
            raise LocatorError("locator has no check segment: %r" % (text,))
        body, suffix = raw.rsplit("#", 1)
        if len(suffix) != 4:
            raise LocatorError("check segment must be four characters: %r" % (text,))
        service_class, check = suffix[0], suffix[1:]
        if service_class not in SERVICE_CLASSES:
            raise LocatorError("unknown service class %r" % (service_class,))
        if any(char not in _HEX for char in check):
            raise LocatorError("check segment is not hexadecimal: %r" % (check,))

        parts = body.split("/")
        if len(parts) != 3:
            raise LocatorError("locator must have three path segments: %r" % (text,))
        head, lateral_part, gate_part = parts
        if "." not in head:
            raise LocatorError("locator head must be district.branch: %r" % (head,))
        district, branch = head.split(".", 1)
        if not district or not branch:
            raise LocatorError("locator head is incomplete: %r" % (head,))
        if not lateral_part.startswith("lat-") or not gate_part.startswith("gate-"):
            raise LocatorError("locator path segments are mislabelled: %r" % (text,))
        lateral_digits = lateral_part[4:]
        gate_digits = gate_part[5:]
        if not lateral_digits.isdigit() or not gate_digits.isdigit():
            raise LocatorError("lateral and gate must be numbered: %r" % (text,))

        if _fold(body) != check:
            raise LocatorError("check segment does not match body: %r" % (text,))

        return cls(
            district=district.upper(),
            branch=branch.upper(),
            lateral=int(lateral_digits),
            gate=int(gate_digits),
            service_class=service_class,
            check=check,
        )


def compose(district, branch, lateral, gate, service_class="c"):
    """Write the locator text for the given parts."""
    if service_class not in SERVICE_CLASSES:
        raise LocatorError("unknown service class %r" % (service_class,))
    body = "%s.%s/lat-%d/gate-%d" % (district.upper(), branch.upper(), lateral, gate)
    return "%s#%s%s" % (body, service_class, _fold(body))
