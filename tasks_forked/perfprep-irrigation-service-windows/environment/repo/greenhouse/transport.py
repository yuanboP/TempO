# Wire layer for the manifold bus.
#
# The bench controller does not speak to the valve hardware directly; it goes
# through a bus endpoint that serialises the whole manifest in one exchange.


class ManifestError(Exception):
    pass


class BusEndpoint:
    # A handle on the manifold bus. Construct it once per process and hand it
    # to whatever needs valve rows.

    def __init__(self, rows, address="bench0"):
        self.address = address
        self._rows = [dict(row) for row in rows]

    def read_all(self):
        return [dict(row) for row in self._rows]

    def stage(self, rows):
        self._rows = [dict(row) for row in rows]


def pull_manifest(endpoint):
    rows = endpoint.read_all()
    for row in rows:
        if "valve_id" not in row:
            raise ManifestError("manifest row without valve_id on %s" % endpoint.address)
    return rows
