"""Correct reference: each subscription asks the apiary for its bloom map."""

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
    "        hive = hive_for(apiary, sub.hive_id)\n",
    "        hive = hive_for(apiary, sub.hive_id)\n        bloom = bloom_map_for(apiary)\n",
)

src = src.replace(
    "                frames=hive.frames,\n",
    "                frames=hive.frames,\n"
    "                shortfall_days=tuple(\n"
    "                    day\n"
    "                    for day in bloom.days()\n"
    "                    if bloom.forage(hive.yard, day) < hive.demand\n"
    "                ),\n",
)

path.write_text(src)
print("naive applied")
