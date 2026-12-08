from .types import Payload, Ticket


class Whirl:
    def __init__(self):
        self._seq = 0

    def engage(self, payload):
        if not isinstance(payload, Payload):
            raise TypeError("engage expects a Payload")
        self._seq += 1
        hawser_id = "H%04d" % self._seq
        tickets = []
        for yarn in payload.yarns:
            tickets.append(
                Ticket(
                    tag=yarn.tag,
                    hawser_id=hawser_id,
                    fibre=yarn.fibre,
                    wrap=yarn.wrap,
                    lay=payload.lay,
                )
            )
        return tickets


MACHINE = Whirl()


def engage(payload):
    return MACHINE.engage(payload)


def hawser_seq():
    return MACHINE._seq
