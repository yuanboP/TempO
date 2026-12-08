"""Reference implementation (careful) for the redistribution feature."""

import io
import os

TARGET = os.path.join("alevin", "redistribution.py")
SENTINEL = "# --- redistribution application ---"

BLOCK = '\n\nclass RedistributionReport:\n    """What a redistribution actually did."""\n\n    def __init__(self, moves, receipts, net):\n        self.moves = tuple(moves)\n        self.receipts = tuple(receipts)\n        self.net = dict(net)\n\n    def __len__(self):\n        return len(self.moves)\n\n    def volume(self):\n        return sum(m.count for m in self.moves)\n\n\ndef _checked_entries(facility, plan, operator):\n    if not operator:\n        raise ValueError("a redistribution needs an operator")\n    entries = []\n    outflow = {}\n    for move in plan.moves:\n        for code in (move.source, move.destination):\n            if not facility.has_tank(code):\n                raise ValueError("no such tank: %s" % code)\n        if move.count <= 0:\n            raise ValueError("move of a non-positive count: %r" % (move.count,))\n        if move.source == move.destination:\n            raise ValueError("move goes nowhere: %s" % move.source)\n        source = facility.tank(move.source)\n        outflow[move.source] = outflow.get(move.source, 0) + move.count\n        if outflow[move.source] > source.population:\n            raise ValueError(\n                "tank %s cannot give up %d" % (move.source, outflow[move.source])\n            )\n        entries.append(entry_for_move(facility, move, operator))\n    return entries\n\n\ndef apply_redistribution(ledger, facility, plan, operator):\n    """Carry out ``plan``: post every move and report what changed."""\n    entries = _checked_entries(facility, plan, operator)\n\n    by_book = {}\n    for index, entry in enumerate(entries):\n        by_book.setdefault(entry.book, []).append(index)\n\n    receipts = [None] * len(entries)\n    for book, indexes in by_book.items():\n        posted = ledger.post_transfers([entries[i] for i in indexes])\n        for index, receipt in zip(indexes, posted):\n            receipts[index] = receipt\n\n    net = {}\n    for move in plan.moves:\n        source = facility.tank(move.source)\n        destination = facility.tank(move.destination)\n        source.population -= move.count\n        destination.population += move.count\n        if destination.cohort is None:\n            destination.cohort = move.cohort\n        net[move.source] = net.get(move.source, 0) - move.count\n        net[move.destination] = net.get(move.destination, 0) + move.count\n    return RedistributionReport(plan.moves, receipts, net)\n'

with io.open(TARGET, encoding="utf-8") as handle:
    source = handle.read()

base = source.split(SENTINEL)[0].rstrip() + "\n"
with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(base + "\n" + SENTINEL + BLOCK)

print("applied careful implementation to %s" % TARGET)
