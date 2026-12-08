from netloft.errors import LoftBoardError
from netloft.models import Rack


class LoftBoard:
    """Talks to the loft's hanging-rack register.

    Callers send a payload through ``hail`` and unpack the reply. The
    register understands ``inspect`` (one or more rack ids) and ``list``.
    """

    def __init__(self, racks):
        self._racks = {}
        for key, rack in dict(racks).items():
            if isinstance(rack, Rack):
                self._racks[str(key)] = rack
            else:
                self._racks[str(key)] = Rack.from_record(rack)

    def hail(self, payload):
        if not isinstance(payload, dict):
            raise LoftBoardError("payload must be a dict")
        action = payload.get("action")
        if action == "inspect":
            ids = list(payload.get("rack_ids") or [])
            found = {}
            for rid in ids:
                rack = self._racks.get(str(rid))
                if rack is not None:
                    found[str(rid)] = rack.to_record()
            return {"ok": True, "racks": found}
        if action == "list":
            return {"ok": True, "ids": list(self._racks.keys())}
        raise LoftBoardError(f"unknown action: {action!r}")
