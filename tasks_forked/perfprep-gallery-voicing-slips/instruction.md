# Voicing slips

Add `voicing_slips(loft)` to `organloft/slips.py`.

Return a list of `(name, load)` pairs covering the loft itself and every
gallery, division, chest, stop, and rank reachable from it. Walk the loft
tree in preorder: emit a unit, then visit each of its `members` in list
order. Pipes do not receive a slip.

The `load` for a unit is the sum of `speech_pipe` over every pipe hanging
from that unit. A slip's load must equal `rank_load` for the same unit.

Leave `slip_title` and `headed_load` unchanged.
