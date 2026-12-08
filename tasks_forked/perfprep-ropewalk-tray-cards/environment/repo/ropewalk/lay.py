class LaidStrand:
    def __init__(self, strand, tension):
        self.strand = strand
        self.tension = float(tension)

    def __repr__(self):
        return "LaidStrand(%r, tension=%.1f)" % (self.strand.key, self.tension)


class Lay:
    def __init__(self, laid):
        self.laid = tuple(laid)

    def keys(self):
        return tuple(item.strand.key for item in self.laid)

    def __len__(self):
        return len(self.laid)

    def __repr__(self):
        return "Lay(%d)" % len(self.laid)


def start_lay(plan, assignments):
    """Begin a lay from mark-to-tension assignments."""
    compiled = plan._register
    laid = []
    for mark, tension in assignments.items():
        spindle = compiled.by_mark[mark]
        laid.append(LaidStrand(spindle.strand, tension))
    return Lay(laid)


def check_heart(plan, mark):
    """Return whether the spindle at *mark* carries the heart strand."""
    spindle = plan._register.by_mark[mark]
    return spindle.strand.heart
