"""The harbour master's berth feed."""

from dataclasses import dataclass


@dataclass(frozen=True)
class BerthRecord:
    """One berth as the harbour master publishes it."""

    berth_id: str
    pier: str
    max_draft_m: float
    relocated_to: str = None
    out_of_service: bool = False


class HarbourFeed:
    """Reads the berth table published by the harbour master."""

    def __init__(self, rows):
        self._rows = [tuple(row) for row in rows]
        self.reads = 0

    def fetch_all(self):
        """Return every published berth record."""
        self.reads += 1
        out = []
        for berth_id, pier, max_draft_m, relocated_to, out_of_service in self._rows:
            out.append(
                BerthRecord(
                    berth_id=berth_id,
                    pier=pier,
                    max_draft_m=float(max_draft_m),
                    relocated_to=relocated_to,
                    out_of_service=bool(out_of_service),
                )
            )
        return out

    def piers(self):
        """Return the distinct pier names, in publication order."""
        seen = []
        for record in self.fetch_all():
            if record.pier not in seen:
                seen.append(record.pier)
        return seen
