"""Digest arithmetic: which reels are worth decoding."""


def admits(digest, tag):
    """True when this reel's digest does not rule the tag out."""
    return tag in digest.tags


def narrow(archive, tag):
    """Reel ids whose digest admits ``tag``, in archive order."""
    memo = archive._narrow_memo()
    hit = memo.get(tag)
    if hit is None:
        hit = tuple(
            rid for rid in archive.reel_ids() if admits(archive.digest(rid), tag)
        )
        memo[tag] = hit
    return list(hit)


def tag_universe(archive):
    seen = set()
    for digest in archive.digests():
        seen.update(digest.tags)
    return frozenset(seen)


def reel_weight(archive, reel_id):
    return archive.digest(reel_id).segment_count
