"""Turning a sheet into runnable instrument batches."""

from functools import cached_property


class BatchPlan:
    """Chunks a sheet into instrument batches, one matrix per batch."""

    def __init__(self, sheet, capacity=12):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.sheet = sheet
        self.capacity = capacity

    @cached_property
    def batches(self):
        keying = self.sheet.keying
        keys = keying.keys
        pending = {key: [] for key in keys}
        for code, record in zip(keying.codes, self.sheet.records):
            pending[keys[code]].append(record.sample_id)
        planned = []
        for key in keys:
            ids = pending[key]
            for start in range(0, len(ids), self.capacity):
                planned.append((key, tuple(ids[start : start + self.capacity])))
        return tuple(planned)

    def batch_count(self):
        return len(self.batches)

    def runtime_slots(self):
        """One slot per batch, numbered from 1 in plan order."""
        return {slot: key for slot, (key, _ids) in enumerate(self.batches, start=1)}
