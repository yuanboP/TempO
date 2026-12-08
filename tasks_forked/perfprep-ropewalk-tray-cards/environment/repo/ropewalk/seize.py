class Seizing:
    def __init__(self, key, turns, whorl):
        self.key = key
        self.turns = int(turns)
        self.whorl = int(whorl)

    def __repr__(self):
        return "Seizing(%r, turns=%d)" % (self.key, self.turns)


def seize_end(plan, mark, turns):
    """Bind the standing end at *mark* with *turns* of seizing twine."""
    spindle = plan._register.by_mark[mark]
    return Seizing(spindle.strand.key, turns, spindle.whorl)
