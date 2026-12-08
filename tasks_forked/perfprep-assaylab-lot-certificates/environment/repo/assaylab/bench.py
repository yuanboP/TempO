"""The bench: the thing that holds analyzers and hands them out."""

from .instrument import Analyzer


class Bench:
    """A bench standing under one `LabConfig`.

    A bench keeps the analyzers it has stood up so that later work on the same
    method lands on the same instrument.
    """

    def __init__(self, config):
        self.config = config
        self._analyzers = {}

    def analyzer(self, method):
        analyzer = self._analyzers.get(method)
        if analyzer is None:
            analyzer = Analyzer(method, self.config)
            analyzer.prime()
            self._analyzers[method] = analyzer
        return analyzer

    def run(self, sample):
        return self.analyzer(sample.method).measure(sample)

    def standing(self):
        return sorted(self._analyzers)

    def tear_down(self):
        self._analyzers.clear()
