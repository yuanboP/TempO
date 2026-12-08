"""Housekeeping passes. These genuinely touch every reel."""

from .scan import iter_reels, iter_segments


def total_duration(archive):
    return sum(segment.duration for segment in iter_segments(archive))


def rebuild_digest_tags(archive):
    """Recompute the tag set of every reel from its decoded segments."""
    rebuilt = {}
    for reel_id, segments in iter_reels(archive):
        tags = set()
        for segment in segments:
            tags.update(segment.tags)
        rebuilt[reel_id] = frozenset(tags)
    return rebuilt


def digest_drift(archive):
    """Reel ids whose stored digest disagrees with the reel contents."""
    rebuilt = rebuild_digest_tags(archive)
    return sorted(
        reel_id
        for reel_id, tags in rebuilt.items()
        if tags != archive.digest(reel_id).tags
    )


def duplicate_segment_ids(archive):
    seen = set()
    dupes = set()
    for segment in iter_segments(archive):
        if segment.seg_id in seen:
            dupes.add(segment.seg_id)
        seen.add(segment.seg_id)
    return sorted(dupes)
