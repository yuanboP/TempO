"""Client for the regional apiary registry.

The registry accepts a lodgement envelope and answers with one entry per record
in it, in the order the records were given.
"""

from dataclasses import dataclass


class RegistryError(RuntimeError):
    """The registry refused an envelope."""


@dataclass(frozen=True)
class Receipt:
    reference: str
    accepted: bool


class Transport:
    """Stand-in for the registry's lodgement endpoint."""

    def __init__(self):
        self.trips = 0
        self.envelopes = []

    def post(self, envelope):
        self.trips += 1
        self.envelopes.append(envelope)
        entries = []
        for record in envelope["records"]:
            entries.append(
                {
                    "reference": "RCP-%s-%s" % (record["kind"][:3].upper(), record["ref"]),
                    "accepted": True,
                }
            )
        return {"lodgement": "LDG-%04d" % self.trips, "entries": entries}


class RegistryGateway:
    """Lodges records against one apiary's registration."""

    REQUIRED = ("kind", "ref")

    def __init__(self, transport=None, apiary_code="AP-000"):
        self.transport = transport if transport is not None else Transport()
        self.apiary_code = apiary_code

    def submit_batch(self, records):
        records = list(records)
        if not records:
            return []
        for record in records:
            for key in self.REQUIRED:
                if key not in record:
                    raise RegistryError("record is missing %r" % key)
        envelope = {"apiary": self.apiary_code, "records": records}
        reply = self.transport.post(envelope)
        entries = reply["entries"]
        if len(entries) != len(records):
            raise RegistryError("registry answered with the wrong number of entries")
        return [Receipt(entry["reference"], entry["accepted"]) for entry in entries]

    def submit_one(self, record):
        return self.submit_batch([record])[0]
