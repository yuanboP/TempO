"""Accumulator rolls for the period close."""


class Roll:
    """Base accumulator fed one posting at a time."""

    def absorb(self, entry):
        raise NotImplementedError

    def settle(self):
        raise NotImplementedError


def sweep(journal, rolls):
    """Feed every posting through each roll, then settle the rolls in order."""
    for entry in journal.entries:
        for roll in rolls:
            roll.absorb(entry)
    return [roll.settle() for roll in rolls]
