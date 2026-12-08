from tipyard.catchment import resolve_origin
from tipyard.models import YardSheet


def compile_sheet(tickets):
    tickets = tuple(tickets)
    seen = {}
    lot_index = {}
    labels = []
    precincts = []
    codes = []
    for ticket in tickets:
        mark = ticket.origin_mark
        if mark not in seen:
            seen[mark] = resolve_origin(mark)
        rec = seen[mark]
        if rec is None:
            codes.append(-1)
            continue
        if rec.lot not in lot_index:
            lot_index[rec.lot] = len(labels)
            labels.append(rec.lot)
            precincts.append(rec.precinct)
        codes.append(lot_index[rec.lot])
    return YardSheet(
        tickets=tickets,
        lot_codes=tuple(codes),
        lot_labels=tuple(labels),
        lot_precincts=tuple(precincts),
    )
