"""Sample-window helpers. A skipper brings one yarn; the clerk writes a line."""

from ropewalk import jack, strands


def spec_for(table, yarn):
    card = jack.press_card(table)
    return strands.read_lay(yarn, card)


def note_for(table, yarn):
    spec = spec_for(table, yarn)
    return strands.ticket_note(yarn, spec)


def line_for(table, yarn):
    spec = spec_for(table, yarn)
    return strands.TicketLine(yarn, spec, strands.ticket_note(yarn, spec))
