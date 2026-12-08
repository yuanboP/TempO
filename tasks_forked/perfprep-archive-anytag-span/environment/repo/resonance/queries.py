"""Read paths over an archive."""

from .digest import narrow
from .scan import iter_segments


def tagged(archive, tag):
    """Every segment carrying ``tag``, in reel order."""
    out = []
    for reel_id in narrow(archive, tag):
        for segment in archive.open_reel(reel_id):
            if tag in segment.tags:
                out.append(segment)
    return out


def count_tagged(archive, tag):
    total = 0
    for reel_id in narrow(archive, tag):
        for segment in archive.open_reel(reel_id):
            if tag in segment.tags:
                total += 1
    return total


def earliest_tagged(archive, tag):
    best = None
    for reel_id in narrow(archive, tag):
        for segment in archive.open_reel(reel_id):
            if tag not in segment.tags:
                continue
            if best is None or (segment.onset, segment.seg_id) < (
                best.onset,
                best.seg_id,
            ):
                best = segment
    return best


def tagged_at(archive, tag, mark):
    """Segments carrying ``tag`` that are live at ``mark``."""
    out = []
    for reel_id in narrow(archive, tag):
        for segment in archive.open_reel(reel_id):
            if tag in segment.tags and segment.covers(mark):
                out.append(segment)
    out.sort(key=lambda s: (s.onset, s.seg_id))
    return out


def untagged(archive):
    """Segments that carry no tags at all."""
    return [segment for segment in iter_segments(archive) if not segment.tags]
