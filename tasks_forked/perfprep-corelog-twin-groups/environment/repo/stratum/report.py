"""Section notes."""

from .profiles import dominant_oxide, profile_index, profile_of


def describe(core) -> str:
    """A one-line note for a single core."""
    profile = profile_of(core)
    if not profile:
        return "%s @ %.1fm: blank" % (core.core_id, core.depth_m)
    parts = ", ".join("%s %.1f%%" % (oxide, share * 100) for oxide, share in profile)
    return "%s @ %.1fm: %s" % (core.core_id, core.depth_m, parts)


def headline(core) -> str:
    """The rock name a geologist would write in the margin for one core."""
    oxide = dominant_oxide(core)
    return {
        "SiO2": "quartzose",
        "CaO": "calcareous",
        "Fe2O3": "ferruginous",
        "Al2O3": "argillaceous",
    }.get(oxide, "undifferentiated")


def log_sheet(cores) -> str:
    """The full log sheet for a tray of cores, one line each."""
    cores = list(cores)
    index = profile_index(cores)
    lines = []
    for core in cores:
        profile = index[core.core_id]
        if profile:
            body = ", ".join(
                "%s %.1f%%" % (oxide, share * 100) for oxide, share in profile
            )
        else:
            body = "blank"
        lines.append("%s @ %.1fm: %s" % (core.core_id, core.depth_m, body))
    return "\n".join(lines)
