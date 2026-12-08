# Cutting beds and the shop's bed rotation.
#
# A bed is a flat grid of cells plus the registration table the plotter
# uses to convert a cell index into a head position.  The registration
# table is derived from the bed's dimensions when the bed is dressed.

import contextlib

# Rail pitch of the plotter gantry, in cell units.
RAIL_PITCH = 7
# Number of registration passes the head makes while dressing a bed.
DRESS_PASSES = 24


def calibrate_grid(width, height):
    # Walk the registration passes and fold the rail pitch into a per-row
    # offset table.  The plotter reads this table for every stroke.
    table = []
    for row in range(height):
        offset = 0
        for pass_no in range(DRESS_PASSES):
            skew = (row * RAIL_PITCH + pass_no * width) % (width + RAIL_PITCH)
            offset = (offset * 31 + skew) % 1000003
        table.append(offset)
    return table


class Bed(object):
    __slots__ = ("width", "height", "cells", "registration", "dressed_for")

    def __init__(self, width, height):
        self.width = int(width)
        self.height = int(height)
        self.cells = bytearray(self.width * self.height)
        self.registration = calibrate_grid(self.width, self.height)
        self.dressed_for = None

    def clear(self):
        cells = self.cells
        for i in range(len(cells)):
            cells[i] = 0
        self.dressed_for = None

    def mark(self, index, value=1):
        self.cells[index] = value

    def marked(self):
        total = 0
        for value in self.cells:
            if value:
                total += 1
        return total

    def head_position(self, index):
        row = index // self.width
        return (self.registration[row] + index % self.width) % 1000003

    def __repr__(self):
        return "Bed(%d, %d)" % (self.width, self.height)


class BedPool(object):
    # The shop keeps dressed beds on a rack, one stack per bed size.

    def __init__(self):
        self._rack = {}
        self.dressed = 0

    @contextlib.contextmanager
    def borrow(self, width, height):
        key = (int(width), int(height))
        stack = self._rack.setdefault(key, [])
        if stack:
            bed = stack.pop()
        else:
            bed = Bed(key[0], key[1])
            self.dressed += 1
        bed.clear()
        try:
            yield bed
        finally:
            stack.append(bed)

    def racked(self):
        return sum(len(stack) for stack in self._rack.values())

    def strip(self):
        self._rack.clear()
        self.dressed = 0


# The rack every station in the shop pulls from.
SHOP_POOL = BedPool()
