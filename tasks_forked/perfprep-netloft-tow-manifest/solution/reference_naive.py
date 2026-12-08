"""Apply the correct-but-costly tow_manifest (reuses counter_slips)."""
from pathlib import Path

TARGET = Path("netloft/clerk.py")
MARKER = "def tow_manifest("
PATCH = """


def tow_manifest(board, rack_ids):
    return counter_slips(board, rack_ids)
"""


def main():
    text = TARGET.read_text()
    if MARKER in text:
        return
    TARGET.write_text(text + PATCH)


if __name__ == "__main__":
    main()
