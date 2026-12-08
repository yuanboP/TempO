class Lift:
    """One layer in a clamp. `under` is the next lift toward the ground."""

    def __init__(self, sod, under=None):
        self.sod = sod
        self.under = under

    def __repr__(self):
        return "Lift(sod=%r)" % (self.sod,)


class Clamp:
    def __init__(self, name, head=None):
        self.name = name
        self.head = head

    def lifts(self):
        out = []
        node = self.head
        while node is not None:
            out.append(node)
            node = node.under
        return out

    def sods(self):
        return [lift.sod for lift in self.lifts() if lift.sod is not None]


def chain_sods(sods):
    head = None
    prev = None
    for sod in sods:
        lift = Lift(sod)
        if head is None:
            head = lift
        else:
            prev.under = lift
        prev = lift
    return head
