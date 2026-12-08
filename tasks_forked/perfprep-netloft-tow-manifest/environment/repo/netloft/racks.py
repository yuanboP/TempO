from netloft.errors import UnknownRack
from netloft.models import Rack


def inspect_rack(board, rack_id):
    reply = board.hail({"action": "inspect", "rack_ids": [rack_id]})
    rec = reply["racks"].get(rack_id)
    if rec is None:
        raise UnknownRack(rack_id)
    return Rack.from_record(rec)


def inspect_racks(board, rack_ids):
    reply = board.hail({"action": "inspect", "rack_ids": list(rack_ids)})
    found = {}
    for rid in rack_ids:
        rec = reply["racks"].get(rid)
        if rec is not None:
            found[rid] = Rack.from_record(rec)
    return found


def list_rack_ids(board):
    reply = board.hail({"action": "list"})
    return list(reply["ids"])
