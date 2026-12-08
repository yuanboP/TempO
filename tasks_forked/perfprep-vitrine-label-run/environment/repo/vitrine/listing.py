
"""The gallery listing."""


def listing(store, pieces):
    """A line per piece: title and the maker's name."""
    makers = store.makers([p.maker_id for p in pieces])
    out = []
    for piece in pieces:
        record = makers.get(piece.maker_id)
        out.append((piece.accession, piece.title,
                    record["name"] if record else "unattributed"))
    return out


def makers_represented(store, pieces):
    """Which makers a set of pieces represents, in first-seen order."""
    makers = store.makers([p.maker_id for p in pieces])
    seen = []
    for piece in pieces:
        record = makers.get(piece.maker_id)
        if record and record["name"] not in seen:
            seen.append(record["name"])
    return seen
