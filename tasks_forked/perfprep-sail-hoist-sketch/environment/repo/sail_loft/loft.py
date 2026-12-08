from sail_loft import cutter
from sail_loft.sail import CutSail


class Loft:
    def __init__(self, chest, rules):
        self.chest = chest
        self.rules = rules
        self._rack = {}

    def unfurl(self, name):
        held = self._rack.get(name)
        if held is not None:
            return held
        source = self.chest.fetch(name)
        sail = CutSail(name, cutter.cut_panels(source, self.rules))
        self._rack[name] = sail
        return sail

    def from_sketch(self, sketch):
        return CutSail(None, cutter.cut_panels(sketch, self.rules))
