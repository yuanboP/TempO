"""Maps free-text answers onto the canonical labels a survey is coded against."""

from . import normalize


class Codebook:
    """Canonical labels plus the aliases a survey wave chose to merge."""

    def __init__(self, aliases=None):
        self.aliases = dict(aliases or {})

    def label_of(self, raw):
        """The canonical label a single answer belongs to."""
        canonical = normalize.canonicalize(raw)
        return self.aliases.get(canonical, canonical)

    def encode(self, values):
        """Code a whole column, returning integer codes and the label table."""
        codes = []
        levels = []
        level_of = {}
        code_of_raw = {}
        for raw in values:
            code = code_of_raw.get(raw)
            if code is None:
                label = self.label_of(raw)
                code = level_of.get(label)
                if code is None:
                    code = len(levels)
                    level_of[label] = code
                    levels.append(label)
                code_of_raw[raw] = code
            codes.append(code)
        return codes, levels
