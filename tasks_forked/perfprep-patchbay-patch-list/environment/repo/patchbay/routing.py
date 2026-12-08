"""Cables between jacks, and the checks a patched rack has to survive."""

from dataclasses import dataclass

from . import errors
from .rack import normalize_label
from .tables import jack_table


@dataclass(frozen=True)
class Cable:
    source: str
    sink: str


@dataclass(frozen=True)
class ResolvedCable:
    cable: Cable
    source: object
    sink: object


def _pair(table, cable):
    source = table.get(normalize_label(cable.source))
    if source is None:
        raise errors.UnknownJack(cable.source)
    sink = table.get(normalize_label(cable.sink))
    if sink is None:
        raise errors.UnknownJack(cable.sink)
    return ResolvedCable(cable, source, sink)


def resolve_cables(rack, cables):
    """Attach every cable to the jacks it names."""
    table = jack_table(rack)
    return [_pair(table, cable) for cable in cables]


def signal_faults(rack, cables):
    """Cables whose ends disagree about direction or signal type."""
    table = jack_table(rack)
    faults = []
    for cable in cables:
        wired = _pair(table, cable)
        if wired.source.kind != "out" or wired.sink.kind != "in":
            faults.append((cable, "direction"))
        elif wired.source.signal != wired.sink.signal:
            faults.append((cable, "signal"))
    return faults


def double_driven(rack, cables):
    """Input labels that more than one cable drives."""
    table = jack_table(rack)
    counted = {}
    for cable in cables:
        sink = normalize_label(cable.sink)
        if table.get(sink) is None:
            raise errors.UnknownJack(cable.sink)
        counted[sink] = counted.get(sink, 0) + 1
    return sorted(label for label, hits in counted.items() if hits > 1)


def trace_chain(rack, start_label, cables):
    """Module names reached by following `cables` outward from `start_label`."""
    table = jack_table(rack)
    outs = {}
    for label, ref in table.items():
        if ref.kind == "out":
            outs.setdefault(ref.module, []).append(label)
    links = {}
    for cable in cables:
        links.setdefault(normalize_label(cable.source), []).append(
            normalize_label(cable.sink)
        )
    start = table.get(normalize_label(start_label))
    if start is None:
        raise errors.UnknownJack(start_label)
    chain = []
    seen = set()
    queue = [start.module]
    while queue:
        module = queue.pop(0)
        if module in seen:
            continue
        seen.add(module)
        chain.append(module)
        for out in sorted(outs.get(module, ())):
            for sink in links.get(out, ()):
                ref = table.get(sink)
                if ref is not None:
                    queue.append(ref.module)
    return chain
