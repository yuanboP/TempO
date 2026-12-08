"""A rack of samples plus the taxonomy it is read against."""

from functools import cached_property

from .keying import MatrixKeying


class SampleSheet:
    """Records in rack order, together with their matrix keying."""

    def __init__(self, taxonomy, records):
        self.taxonomy = taxonomy
        self.records = tuple(records)

    def __len__(self):
        return len(self.records)

    @cached_property
    def keying(self):
        return MatrixKeying(self.taxonomy, [r.descriptor for r in self.records])

    def matrix_of(self, record):
        """Matrix key carried by one record."""
        return self.taxonomy.resolve(record.descriptor)

    def matrix_keys(self):
        """Distinct matrix keys, in order of first appearance."""
        return self.keying.keys

    def sample_ids(self):
        return [record.sample_id for record in self.records]

    def counts_by_matrix(self):
        """How many records sit under each matrix key."""
        keys = self.keying.keys
        tally = {key: 0 for key in keys}
        for code in self.keying.codes:
            tally[keys[code]] += 1
        return tally

    def volume_by_matrix(self):
        """Total vial volume under each matrix key."""
        keys = self.keying.keys
        totals = {key: 0.0 for key in keys}
        for code, record in zip(self.keying.codes, self.records):
            totals[keys[code]] += record.volume_ml
        return totals

    def heaviest_matrix(self):
        """Matrix key holding the most records, ties broken by first appearance."""
        counts = self.counts_by_matrix()
        best = None
        for key in self.keying.keys:
            if best is None or counts[key] > counts[best]:
                best = key
        return best
