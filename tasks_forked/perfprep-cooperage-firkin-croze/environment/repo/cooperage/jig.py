from cooperage.cask import Groove


def file_blank(bilge):
    if bilge < 1:
        raise ValueError("bilge must be positive")
    return [(i * 7 + bilge) % 13 for i in range(bilge)]


class CrozeJig:
    def __init__(self, bilge):
        self.bilge = bilge
        self.teeth = file_blank(bilge)
        self.chime_inset = 0
        self.depth = 1

    def set_chime(self, inset):
        if inset < 0:
            raise ValueError("chime inset must be non-negative")
        self.chime_inset = inset

    def set_depth(self, depth):
        if depth < 1:
            raise ValueError("depth must be at least 1")
        self.depth = depth

    def clear(self):
        self.chime_inset = 0
        self.depth = 1

    def cut(self, cask):
        kerf = (sum(self.teeth) % 17) + self.depth
        return Groove(
            radius=cask.inner_diameter // 2,
            depth=self.depth,
            chime_inset=self.chime_inset,
            stave_count=cask.stave_count,
            kerf=kerf,
        )


def dress_jig(bilge, chime_inset=0):
    jig = CrozeJig(bilge)
    if chime_inset:
        jig.set_chime(chime_inset)
    return jig
