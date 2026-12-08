from pathlib import Path

Path("cooperage/bench.py").write_text(
    '''from cooperage.cask import Cask, Groove
from cooperage.cut import groove_depth
from cooperage.rack import JigRack


class Cooperage:
    def __init__(self):
        self.rack = JigRack()

    def croze_barrel(self, cask):
        if cask.kind != "barrel":
            raise ValueError("expected barrel")
        if cask.stave_count < 8:
            raise ValueError("too few staves")
        jig = self.rack.take(cask.bilge)
        try:
            jig.set_chime(24)
            jig.set_depth(groove_depth(cask.stave_thickness))
            return jig.cut(cask)
        finally:
            self.rack.give(jig)

    def croze_hogshead(self, cask):
        if cask.kind != "hogshead":
            raise ValueError("expected hogshead")
        if cask.stave_count < 8:
            raise ValueError("too few staves")
        jig = self.rack.take(cask.bilge)
        try:
            jig.set_chime(28)
            jig.set_depth(groove_depth(cask.stave_thickness))
            return jig.cut(cask)
        finally:
            self.rack.give(jig)

    def croze_kilderkin(self, cask):
        if cask.kind != "kilderkin":
            raise ValueError("expected kilderkin")
        if cask.stave_count < 8:
            raise ValueError("too few staves")
        jig = self.rack.take(cask.bilge)
        try:
            jig.set_chime(20)
            jig.set_depth(groove_depth(cask.stave_thickness))
            return jig.cut(cask)
        finally:
            self.rack.give(jig)

    def croze_firkin(self, cask):
        if cask.kind != "firkin":
            raise ValueError("expected firkin")
        if cask.stave_count < 8:
            raise ValueError("too few staves")
        jig = self.rack.take(cask.bilge)
        try:
            jig.set_chime(18)
            jig.set_depth(groove_depth(cask.stave_thickness))
            return jig.cut(cask)
        finally:
            self.rack.give(jig)
'''
)
