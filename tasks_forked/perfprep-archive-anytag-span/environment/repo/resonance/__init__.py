"""resonance -- a small field-recording archive."""

from .model import Segment, TagDigest, pack, unpack
from .store import Archive, ReelMissing
from .digest import admits, narrow, tag_universe, reel_weight
from .scan import iter_segments, iter_reels, collect
from .queries import tagged, count_tagged, earliest_tagged, tagged_at, untagged
from .maintenance import (
    total_duration,
    rebuild_digest_tags,
    digest_drift,
    duplicate_segment_ids,
)

__all__ = [
    "Segment",
    "TagDigest",
    "pack",
    "unpack",
    "Archive",
    "ReelMissing",
    "admits",
    "narrow",
    "tag_universe",
    "reel_weight",
    "iter_segments",
    "iter_reels",
    "collect",
    "tagged",
    "count_tagged",
    "earliest_tagged",
    "tagged_at",
    "untagged",
    "total_duration",
    "rebuild_digest_tags",
    "digest_drift",
    "duplicate_segment_ids",
]
