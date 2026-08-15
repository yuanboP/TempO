
"""The route listing the admin page renders."""

from .router import WILDCARD


def sections(router):
    """Routes grouped by their first segment, for display."""
    out = []
    for head, routes in router.by_head.items():
        label = "(parameter)" if head == WILDCARD else head or "(root)"
        out.append({"head": head, "label": label,
                    "names": [route.name for route in routes]})
    out.sort(key=lambda section: section["label"])
    return out


def render(router):
    """One line per group."""
    return "\n".join(
        f"{section['label']}: {', '.join(section['names'])}" for section in sections(router)
    )
