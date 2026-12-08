"""One-off checks run when a loom is commissioned onto the floor."""

from .harness import UnknownSlot


def check_pattern(harness):
    """Confirm every pattern field names a slot the loom actually writes."""
    missing = []
    for field in harness.pattern:
        try:
            harness.binding_for(field.label)
        except UnknownSlot:
            missing.append(field.label)
    return missing


def describe_slot(harness, label):
    """Human-readable one-liner for a single slot, used by the floor console."""
    binding = harness.binding_for(label)
    return "%s -> %s [%s] @%d" % (
        binding.label,
        binding.field,
        binding.unit or "-",
        binding.offset,
    )
