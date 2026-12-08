"""Order in which the floor crew should walk the racks."""

from .states import DUE, SEVERITY, URGENT, classify


def racking_order(registry, day):
    """Codes of the casks that want attention, worst first."""
    manifest = registry.manifest()
    ranked = []
    for record in manifest.records():
        state = classify(record, day)
        if state not in (DUE, URGENT):
            continue
        ranked.append((SEVERITY[state], record.rack, record.code))
    ranked.sort()
    return [code for _, _, code in ranked]
