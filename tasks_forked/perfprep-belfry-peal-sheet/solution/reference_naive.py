#!/usr/bin/env python3
from pathlib import Path
Path('belfry/peal.py').write_text('"""Peal sheets drawn up from a tower\'s bells."""\n\nfrom belfry.helpers import load_bells\nfrom belfry.types import PealError, PealLine, PealOrder, PealSheet\n\n\ndef compose_peal_sheet(tower, order: PealOrder) -> PealSheet:\n    lines = []\n    for bell in load_bells(tower, order.marks):\n        if bell is None or bell.clapper != "free":\n            continue\n        lines.append(PealLine(bell.mark, bell.note, bell.cwt, bell.clapper))\n    if len(lines) < 3:\n        raise PealError("a peal sheet needs at least three bells")\n    tenor = max(range(len(lines)), key=lambda i: (lines[i].cwt, i))\n    return PealSheet(order.method, tuple(lines), lines[tenor].mark)\n')
print('applied naive')
