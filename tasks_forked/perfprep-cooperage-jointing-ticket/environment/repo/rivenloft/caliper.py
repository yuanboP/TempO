"""Face calipers for a single stave."""


def caliper_stave(stave):
    """Dressed length of one stave after croze bites and the joint shave."""
    dressed = stave.bilge + 2 * stave.croze
    for sample in stave.grain:
        dressed += sample
    return dressed - stave.shave
