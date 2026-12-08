"""Audits over a frame and the plan that produced it."""

from . import registry


def unclaimed(frame, plan):
    """Mounted handles that no spec in ``plan`` asks for."""
    mounted = registry.build_handle_map(frame)
    wanted = set()
    for spec in plan.specs:
        wanted.add(registry.normalize_handle(spec.handle))
        if spec.supersedes:
            wanted.add(registry.normalize_handle(spec.supersedes))
    loose = []
    for handle, strand in mounted.items():
        if handle == registry.normalize_handle(strand.handle) and handle not in wanted:
            loose.append(handle)
    return sorted(loose)


def duplicate_handles(frame):
    """Handles mounted more than once on ``frame``."""
    seen = {}
    for strand in frame.strands:
        key = registry.normalize_handle(strand.handle)
        seen[key] = seen.get(key, 0) + 1
    return sorted(handle for handle, count in seen.items() if count > 1)
