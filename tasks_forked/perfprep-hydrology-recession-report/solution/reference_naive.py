
import io
import os

BLOCK = """

def recession_report(archive, gauge_ids, window):
    "Recession summary for each distinct gauge id, keyed in first-seen order."
    summaries = {}
    for gauge_id in gauge_ids:
        values = archive.read(gauge_id, window).values()
        summaries[gauge_id] = {
            "constant": recession_constant(values),
            "baseflow_index": baseflow_index(values),
            "receding": is_receding(values),
            "span": len(values),
        }
    return summaries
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

print("naive applied")
