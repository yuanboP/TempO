"""Dense valuation-band codes for a set of parcels."""

from .zones import band_letter


class BandIndex:
    """Parcel identifiers, their band codes, and the band labels those codes name."""

    def __init__(self, pids, codes, labels):
        self.pids = pids
        self.codes = codes
        self.labels = labels
        self._position = {pid: position for position, pid in enumerate(pids)}

    def __len__(self):
        return len(self.pids)

    @classmethod
    def build(cls, parcels, zones):
        compiled = zones.compiled()
        pids = []
        codes = []
        labels = []
        seen = {}
        for parcel in parcels:
            rule = zones.rule_for(parcel.zone_code, compiled)
            label = band_letter(rule, parcel.assessed_value)
            code = seen.get(label)
            if code is None:
                code = len(labels)
                seen[label] = code
                labels.append(label)
            pids.append(parcel.pid)
            codes.append(code)
        return cls(tuple(pids), tuple(codes), tuple(labels))

    def code_of(self, pid):
        return self.codes[self._position[pid]]

    def label_of(self, pid):
        return self.labels[self.code_of(pid)]

    def groups(self):
        """Band label -> the parcel identifiers carrying it, in roll order."""
        collected = {label: [] for label in self.labels}
        for pid, code in zip(self.pids, self.codes):
            collected[self.labels[code]].append(pid)
        return {label: tuple(members) for label, members in collected.items()}
