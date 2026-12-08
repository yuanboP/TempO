"""Shared bench fixtures."""

from benchtop.link import InstrumentLink
from benchtop.plate import Plate, Well
from benchtop.registers import status_address, well_address

REAGENTS = ("lysate", "buffer", "tracer")
NOMINAL_BY_ROW = (200.0, 150.0, 100.0, 250.0)


def demo_plate(rows=4, cols=6):
    wells = []
    for row in range(rows):
        for col in range(cols):
            wells.append(Well(
                "%s%d" % ("ABCDEFGH"[row], col + 1),
                row, col,
                REAGENTS[(row + col) % len(REAGENTS)],
                NOMINAL_BY_ROW[row % len(NOMINAL_BY_ROW)],
            ))
    return Plate("demo", wells)


def demo_link(plate, frame_limit=96):
    cells = {}
    for index, well in enumerate(plate.wells):
        cells[well_address(well.row, well.col)] = 1000 + index * 3500
    for index in range(8):
        cells[status_address(index)] = 1 if index == 0 else 0
    return InstrumentLink(cells, frame_limit=frame_limit)
