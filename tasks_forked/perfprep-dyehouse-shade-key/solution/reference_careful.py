import io
import os

PATH = os.path.join("dyehouse", "planning.py")
src = io.open(PATH, encoding="utf-8").read()

src = src.replace(
    "from .calibration import bath_volume\n",
    "from .calibration import bath_volume, retint, shade_key\n",
    1,
)

anchor = "        \"total_minutes\": clock,\n    }\n    return record\n"
assert anchor in src, "plan_lot record block not found"
src = src.replace(
    anchor,
    "        \"total_minutes\": clock,\n"
    "    }\n"
    "    tinted = retint(bundle, lot.tint_offset)\n"
    "    record[\"shade_key\"] = shade_key(tinted)\n"
    "    return record\n",
    1,
)

io.open(PATH, "w", encoding="utf-8").write(src)
print("careful applied")
