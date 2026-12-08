from ropewalk.errors import DuplicateMark


class Register:
    def __init__(self, spindles):
        by_mark = {}
        by_key = {}
        order = []
        for spindle in spindles:
            mark = spindle.mark
            if mark in by_mark:
                raise DuplicateMark(mark)
            by_mark[mark] = spindle
            by_key.setdefault(spindle.strand.key, []).append(spindle)
            order.append(mark)
        self.by_mark = by_mark
        self.by_key = by_key
        self.order = tuple(order)

    def __repr__(self):
        return "Register(marks=%d)" % len(self.order)
