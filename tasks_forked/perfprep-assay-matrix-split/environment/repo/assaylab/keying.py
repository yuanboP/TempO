"""Factorised matrix labels for a fixed run of descriptors."""

from functools import cached_property


class MatrixKeying:
    """Codes and keys for one run of descriptors.

    ``keys`` holds each distinct matrix key in order of first appearance and
    ``codes`` holds, per descriptor, the offset of its key inside ``keys``.
    """

    def __init__(self, taxonomy, descriptors):
        self._taxonomy = taxonomy
        self._descriptors = tuple(descriptors)

    def __len__(self):
        return len(self._descriptors)

    @cached_property
    def _factorised(self):
        keys = []
        offsets = {}
        codes = []
        for label in self._taxonomy.resolve_many(self._descriptors):
            code = offsets.get(label)
            if code is None:
                code = len(keys)
                offsets[label] = code
                keys.append(label)
            codes.append(code)
        return tuple(keys), tuple(codes)

    @property
    def keys(self):
        return self._factorised[0]

    @property
    def codes(self):
        return self._factorised[1]

    def code_of(self, key):
        """Offset of ``key`` in ``keys``, or ``-1`` when it is absent."""
        try:
            return self.keys.index(key)
        except ValueError:
            return -1
