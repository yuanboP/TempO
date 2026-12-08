"""Mill-floor bookkeeping built on top of readers."""

from .reader import FrameReader, decode


class Loom(object):
    def __init__(self, ident, harness):
        self.ident = ident
        self.harness = harness
        self.reader = FrameReader(harness)

    def cloth(self, frames):
        return self.reader.read_all(frames)

    def mean(self, label, frames):
        readings = self.reader.channel(label, frames)
        if not readings:
            return 0.0
        return round(sum([v for _, v in readings]) / len(readings), 3)


class Mill(object):
    def __init__(self, looms=()):
        self.looms = list(looms)

    def add(self, loom):
        self.looms.append(loom)
        return loom

    def shift_report(self, label, frames_by_loom):
        report = {}
        for loom in self.looms:
            report[loom.ident] = loom.mean(label, frames_by_loom.get(loom.ident, []))
        return report

    def widest(self):
        return max(self.looms, key=lambda loom: len(loom.harness.labels()))
