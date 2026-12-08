"""Tie a slot layout to a pattern."""

from .layout import canonical_unit
from .pattern import Pattern


class UnknownSlot(KeyError):
    """Raised when a label names no slot in the harness."""


class MismatchedUnit(ValueError):
    """Raised when a pattern field disagrees with the slot it names."""


class Binding(object):
    """A slot that a pattern field claims."""

    __slots__ = ("label", "field", "unit", "offset", "scale")

    def __init__(self, label, field, unit, offset, scale):
        self.label = label
        self.field = field
        self.unit = unit
        self.offset = offset
        self.scale = scale

    def __repr__(self):
        return "Binding(%r -> %r)" % (self.label, self.field)


def binding_map_for(layout, pattern):
    """Work out which slot each pattern field claims, keyed by slot label."""
    bindings = {}
    for slot in layout.ordered():
        field = pattern.field_for_label(slot.label)
        if field is None:
            continue
        slot_unit = canonical_unit(slot.unit)
        field_unit = canonical_unit(field.unit)
        if field_unit and field_unit != slot_unit:
            raise MismatchedUnit("%s: %s vs %s" % (slot.label, slot_unit, field_unit))
        bindings[slot.label] = Binding(
            slot.label, field.name, slot_unit, slot.offset, slot.scale
        )
    for field in pattern.required():
        if field.label not in bindings:
            raise UnknownSlot(field.label)
    return bindings


class Harness(object):
    """A layout and a pattern, tied together for one loom."""

    def __init__(self, layout, pattern):
        self.layout = layout
        self.pattern = pattern
        self._bindings = None

    def ensure_ready(self):
        if self._bindings is None:
            self._bindings = binding_map_for(self.layout, self.pattern)
        return self

    @property
    def bindings(self):
        if self._bindings is None:
            raise RuntimeError("harness not ready; call ensure_ready() first")
        return self._bindings

    def binding_for(self, label):
        try:
            return binding_map_for(self.layout, self.pattern)[label]
        except KeyError:
            raise UnknownSlot(label)

    def labels(self):
        return tuple([slot.label for slot in self.layout.ordered()])

    def __repr__(self):
        return "Harness(%s/%s)" % (self.layout.name, self.pattern.name)
