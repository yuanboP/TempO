
import io
import os
import re

BLOCK = """

def recession_report(archive, gauge_ids, window):
    "Recession summary for each distinct gauge id, keyed in first-seen order."
    ordered = []
    for gauge_id in gauge_ids:
        if gauge_id not in ordered:
            ordered.append(gauge_id)
    fetched = archive.read_many(ordered, window)
    summaries = {}
    for series in fetched:
        values = series.values()
        summaries[series.gauge_id] = {
            "constant": recession_constant(values),
            "baseflow_index": baseflow_index(values),
            "receding": is_receding(values),
            "span": len(values),
        }
    return {gauge_id: summaries[gauge_id] for gauge_id in ordered}
"""

path = os.path.join("stagewatch", "recession.py")
with io.open(path, encoding="utf-8") as handle:
    source = handle.read()
if "def recession_report" not in source:
    source = source.rstrip("\n") + "\n" + BLOCK
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source)

init = os.path.join("stagewatch", "__init__.py")
with io.open(init, encoding="utf-8") as handle:
    text = handle.read()
if "recession_report" not in text:
    text = text.replace(
        "from .recession import baseflow_index, is_receding, recession_constant",
        "from .recession import (baseflow_index, is_receding, recession_constant,\n"
        "                        recession_report)",
    )
    text = text.replace('    "recession_constant",', '    "recession_constant",\n    "recession_report",')
    with io.open(init, "w", encoding="utf-8") as handle:
        handle.write(text)

print("careful applied")
