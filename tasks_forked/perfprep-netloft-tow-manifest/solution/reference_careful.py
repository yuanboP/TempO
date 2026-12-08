"""Apply the tow_manifest that walks the loft register once."""
from pathlib import Path

TARGET = Path("netloft/clerk.py")
MARKER = "def tow_manifest("
IMPORT_LINE = "from netloft.racks import inspect_rack"
IMPORT_BOTH = "from netloft.racks import inspect_rack, inspect_racks"
PATCH = """


def tow_manifest(board, rack_ids):
    found = inspect_racks(board, list(rack_ids))
    slips = []
    for rid in rack_ids:
        rack = found.get(rid)
        if rack is None:
            continue
        slips.append(
            {
                "rack_id": rack.rack_id,
                "mesh_mm": rack.mesh_mm,
                "twine": rack.twine,
                "holes": rack.holes,
                "ready_to_tow": bool(
                    rack.holes <= rack.tow_hole_limit and rack.tar_cured
                ),
            }
        )
    return slips
"""


def main():
    text = TARGET.read_text()
    if MARKER in text:
        return
    if IMPORT_LINE in text and IMPORT_BOTH not in text:
        text = text.replace(IMPORT_LINE, IMPORT_BOTH, 1)
    TARGET.write_text(text + PATCH)


if __name__ == "__main__":
    main()
