"""Blending: marrying casks into a vatting."""


class BlendPlanner:
    """Builds vattings out of a settled view of the cellar."""

    def __init__(self, snapshot):
        self.snapshot = snapshot

    def vatting_strength(self, codes):
        total = 0.0
        seen = 0
        for code in codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            total += profile.strength
            seen += 1
        if not seen:
            return 0.0
        return round(total / seen, 3)

    def marry(self, codes, seasons=4):
        out = []
        for code in codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            curve = self.snapshot.curve(code)
            gain = sum(curve[:min(seasons, len(curve))])
            out.append((code, round(profile.strength + gain, 3)))
        out.sort(key=lambda row: (-row[1], row[0]))
        return out

    def oak_spread(self, codes):
        marks = []
        for code in codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            marks.append(profile.oak_index)
        if not marks:
            return 0
        return max(marks) - min(marks)
