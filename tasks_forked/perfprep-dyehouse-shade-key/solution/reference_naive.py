import io
import os

PATH = os.path.join("dyehouse", "planning.py")
src = io.open(PATH, encoding="utf-8").read()

src = src.replace(
    "from .calibration import bath_volume\n"
    "from .loading import bundles_for_recipes\n",
    "from .calibration import bath_volume, shade_key\n"
    "from .loading import bundles_for_recipes, calibration_for\n",
    1,
)

anchor = "        \"total_minutes\": clock,\n    }\n    return record\n"
assert anchor in src, "plan_lot record block not found"
src = src.replace(
    anchor,
    "        \"total_minutes\": clock,\n"
    "    }\n"
    "    record[\"shade_key\"] = shade_key(calibration_for(lot, catalog))\n"
    "    return record\n",
    1,
)

io.open(PATH, "w", encoding="utf-8").write(src)
print("naive applied")
