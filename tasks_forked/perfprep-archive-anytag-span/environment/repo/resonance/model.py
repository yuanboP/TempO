"""Value types held by the archive."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Segment:
    """A single recorded stretch of audio inside a reel."""

    seg_id: str
    reel_id: str
    tags: frozenset
    onset: int
    duration: int

    @property
    def offset(self):
        return self.onset + self.duration

    def covers(self, mark):
        return self.onset <= mark < self.offset


@dataclass(frozen=True)
class TagDigest:
    """Summary of the tags that appear anywhere inside one reel."""

    reel_id: str
    tags: frozenset
    segment_count: int


def pack(segment):
    """Flatten a Segment into the tuple form the archive stores on disk."""
    return (
        segment.seg_id,
        tuple(sorted(segment.tags)),
        segment.onset,
        segment.duration,
    )


def unpack(reel_id, row):
    seg_id, tags, onset, duration = row
    return Segment(
        seg_id=seg_id,
        reel_id=reel_id,
        tags=frozenset(tags),
        onset=onset,
        duration=duration,
    )
