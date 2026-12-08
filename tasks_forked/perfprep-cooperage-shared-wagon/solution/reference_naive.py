#!/usr/bin/env python3
from pathlib import Path

PATH = Path("cooperage/yard.py")
text = PATH.read_text()
marker = "def shared_wagon("
if marker not in text:
    text = text.rstrip() + """


def shared_wagon(morning, afternoon):
    found = []
    for lot in morning:
        if find_mate(lot, afternoon) is not None:
            found.append(lot)
    return found
"""
    PATH.write_text(text + "\n")
