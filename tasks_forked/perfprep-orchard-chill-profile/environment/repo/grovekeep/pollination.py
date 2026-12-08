"""Pollen group bookkeeping."""


def pollen_groups(session):
    """Map each pollen group to the block ids planted with it."""
    view = session.mirror.snapshot()
    groups = {}
    for block in sorted(session.blocks, key=lambda b: b.block_id):
        record = view.get(block.variety)
        if record is None:
            continue
        groups.setdefault(record.pollen_group, []).append(block.block_id)
    return groups


def unpartnered(session):
    """Return block ids whose pollen group has no second block."""
    groups = pollen_groups(session)
    lonely = []
    for members in groups.values():
        if len(members) == 1:
            lonely.extend(members)
    return sorted(lonely)
