#!/usr/bin/env python3
"""Efficient reference: resolve the whole list against one rack table."""

import io
import os

PATH = os.path.join("patchbay", "routing.py")

BLOCK = """

@dataclass(frozen=True)
class PatchReport:
    cables: list
    skipped: list


def apply_patch_list(rack, entries):
    \"\"\"Apply a saved patch list to `rack`, reporting the lines that did not take.\"\"\"
    table = jack_table(rack)
    cables = []
    skipped = []
    driven = set()
    for index, entry in enumerate(entries):
        source = normalize_label(entry[0])
        sink = normalize_label(entry[1])
        source_ref = table.get(source)
        if source_ref is None:
            skipped.append((index, "unknown-source"))
            continue
        sink_ref = table.get(sink)
        if sink_ref is None:
            skipped.append((index, "unknown-sink"))
            continue
        if source_ref.kind != "out" or sink_ref.kind != "in":
            skipped.append((index, "direction"))
            continue
        if source_ref.signal != sink_ref.signal:
            skipped.append((index, "signal"))
            continue
        if sink in driven:
            skipped.append((index, "occupied"))
            continue
        driven.add(sink)
        cables.append(Cable(source, sink))
    return PatchReport(cables, skipped)
"""

with io.open(PATH, "r", encoding="utf-8") as handle:
    text = handle.read()

if "def apply_patch_list(" not in text:
    text = text.rstrip("\n") + "\n" + BLOCK

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(text)

print("applied careful -> %s" % PATH)
