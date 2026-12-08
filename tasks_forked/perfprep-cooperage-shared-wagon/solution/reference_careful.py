#!/usr/bin/env python3
from pathlib import Path

PATH = Path("cooperage/yard.py")
text = PATH.read_text()
marker = "def shared_wagon("
if marker not in text:
    text = text.rstrip() + """


def shared_wagon(morning, afternoon):
    book = CrozeBook()
    for lot in afternoon:
        book.mark(lot)
    found = []
    for lot in morning:
        if book.knows(lot):
            found.append(lot)
    return found
"""
    PATH.write_text(text + "\n")
