import io, os

BODY = '"""Berthing notices handed to each skipper on arrival."""\n\nfrom dataclasses import dataclass\n\nfrom .relocation import follow_relocation\n\n\n@dataclass(frozen=True)\nclass Notice:\n    """A single berthing notice."""\n\n    call_sign: str\n    berth_id: str\n    pier: str\n    state: str\n\n\ndef build_notices(harbour):\n    """Return one :class:`Notice` per queued vessel, in queue order."""\n    records = harbour.registry.by_id()\n    notices = []\n    for vessel in harbour.queue:\n        berth = follow_relocation(records, vessel.berth_id)\n        if berth is None or berth.out_of_service:\n            notices.append(Notice(vessel.call_sign, None, None, "holding"))\n            continue\n        if berth.max_draft_m + harbour.tide_m < vessel.draft_m:\n            state = "aground"\n        else:\n            state = "alongside"\n        notices.append(Notice(vessel.call_sign, berth.berth_id, berth.pier, state))\n    return notices\n'

path = os.path.join('moorage', 'notices.py')
with io.open(path, 'w', encoding='utf-8') as handle:
    handle.write(BODY)
print('wrote ' + path)
