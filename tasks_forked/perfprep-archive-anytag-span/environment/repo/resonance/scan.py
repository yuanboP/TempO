"""Whole-archive walks."""


def iter_segments(archive):
    """Yield every segment in the archive, reel by reel."""
    for reel_id in archive.reel_ids():
        for segment in archive.open_reel(reel_id):
            yield segment


def iter_reels(archive):
    for reel_id in archive.reel_ids():
        yield reel_id, archive.open_reel(reel_id)


def collect(archive, reel_ids, keep):
    """Decode the named reels and keep the segments matching ``keep``."""
    out = []
    for reel_id in reel_ids:
        for segment in archive.open_reel(reel_id):
            if keep(segment):
                out.append(segment)
    return out
