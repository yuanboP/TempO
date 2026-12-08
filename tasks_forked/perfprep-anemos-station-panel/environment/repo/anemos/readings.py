
"""The readings path."""


def readings(link, names):
    """The samples behind a set of gauges, in one round trip."""
    wanted = []
    for name in names:
        if name not in wanted:
            wanted.append(name)
    return link.exchange(wanted)


def coverage(link, names):
    """Which of these gauges the network reports, in the order given."""
    got = readings(link, names)
    return [name for name in names if name in got]


def latest(link, names):
    """The last sample on each of these gauges."""
    got = readings(link, names)
    return {name: samples[-1] for name, samples in got.items() if samples}
