def _coded_tickets(sheet):
    for code, ticket in zip(sheet.lot_codes, sheet.tickets):
        if code < 0:
            continue
        yield code, ticket


def tonnes_by_lot(sheet):
    acc = [0.0] * len(sheet.lot_labels)
    for code, ticket in _coded_tickets(sheet):
        acc[code] += ticket.tonnes
    return {sheet.lot_labels[i]: acc[i] for i in range(len(acc))}


def ticket_count_by_lot(sheet):
    acc = [0] * len(sheet.lot_labels)
    for code, _ticket in _coded_tickets(sheet):
        acc[code] += 1
    return {sheet.lot_labels[i]: acc[i] for i in range(len(acc))}


def mean_moisture_by_lot(sheet):
    weight = [0.0] * len(sheet.lot_labels)
    moist = [0.0] * len(sheet.lot_labels)
    for code, ticket in _coded_tickets(sheet):
        weight[code] += ticket.tonnes
        moist[code] += ticket.moisture * ticket.tonnes
    out = {}
    for i, lot in enumerate(sheet.lot_labels):
        if weight[i] == 0:
            continue
        out[lot] = moist[i] / weight[i]
    return out


def tickets_in_lot(sheet, lot):
    try:
        code = sheet.lot_labels.index(lot)
    except ValueError:
        return []
    found = []
    for c, ticket in _coded_tickets(sheet):
        if c == code:
            found.append(ticket)
    return found
