
"""Previewing a label before it is despatched."""

from .template import MissingSlot


def slot_value(bindings, name):
    """The value bound to a slot, first binding wins."""
    for binding in bindings:
        if binding.key == name:
            return binding.value
    raise MissingSlot(name)


def filled(template, bindings, slot):
    """What one slot of a template would be filled with."""
    if slot not in template.slots:
        raise MissingSlot(slot)
    return slot_value(bindings, slot)


def unbound(template, bindings):
    """Which of a template's slots have no binding, in template order."""
    out = []
    for slot in template.slots:
        try:
            slot_value(bindings, slot)
        except MissingSlot:
            out.append(slot)
    return out
