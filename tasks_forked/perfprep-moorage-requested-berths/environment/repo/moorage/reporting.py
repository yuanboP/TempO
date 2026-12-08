"""Text and tabular views of a quay."""

from .index import normalise_code


def wall_table(quay):
    """One row per berth: code, usable metres, declared depth."""
    index = quay.berth_index
    rows = sorted(index.items(), key=lambda item: item[1].ordinal)
    return [(code, slot.usable_length_m, slot.berth.draft_m) for code, slot in rows]


def service_roll(quay):
    """Which berth codes offer each canonical service."""
    index = quay.berth_index
    roll = {}
    for code, slot in index.items():
        for service in slot.services:
            roll.setdefault(service, []).append(code)
    return {service: tuple(sorted(codes)) for service, codes in roll.items()}


def berth_line(quay, code):
    """A one-line description of a single berth."""
    slot = quay.berth_index[normalise_code(code)]
    return "%s  %6.1f m  %4.1f m" % (
        slot.berth.code,
        slot.usable_length_m,
        slot.berth.draft_m,
    )
