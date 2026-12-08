
"""The dashboard."""

from .link import NoSuchGauge


def gauge(link, name):
    """The samples behind one gauge."""
    return link.ask(name)


def summarise(samples):
    """The summary the dashboard shows for a run of samples."""
    if not samples:
        return {"n": 0, "mean": None, "peak": None}
    return {"n": len(samples),
            "mean": round(sum(samples) / len(samples), 3),
            "peak": max(samples)}


def tile(link, name):
    """The dashboard tile for one gauge."""
    try:
        return summarise(gauge(link, name))
    except NoSuchGauge:
        return None
