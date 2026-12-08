"""Efficient reference: the bloom map is made before the subscription loop."""

import pathlib

path = pathlib.Path("apiary/notices.py")
src = path.read_text()

src = src.replace(
    "from .model import hive_for",
    "from .bloom import bloom_map_for\nfrom .model import hive_for",
)

src = src.replace(
    "    frames: int\n",
    "    frames: int\n    shortfall_days: tuple\n",
)

src = src.replace(
    'def yard_notices(apiary):',
    "def _shortfall_days(bloom, hive):\n"
    "    days = []\n"
    "    for day in bloom.days():\n"
    "        if bloom.forage(hive.yard, day) < hive.demand:\n"
    "            days.append(day)\n"
    "    return tuple(days)\n"
    "\n"
    "\n"
    "def yard_notices(apiary):",
)

src = src.replace(
    "    notices = []\n    for sub in apiary.subscriptions:",
    "    bloom = bloom_map_for(apiary)\n    notices = []\n    for sub in apiary.subscriptions:",
)

src = src.replace(
    "                frames=hive.frames,\n",
    "                frames=hive.frames,\n                shortfall_days=_shortfall_days(bloom, hive),\n",
)

path.write_text(src)
print("careful applied")
