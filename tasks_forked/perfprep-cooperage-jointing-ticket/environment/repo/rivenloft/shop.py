"""Front counter: quotes and cluster cut lists."""

from .raising import raise_cask, walk_pieces
from .tickets import heading_blank, hoop_order


def quote(cask):
    hoops = hoop_order(cask)
    heads = heading_blank(cask)
    return {"hoops": hoops, "heading_run": heads, "run": cask.run}


def cut_list(cask):
    raise_cask(cask)
    rows = []
    for piece in walk_pieces(cask):
        if piece.kind == "cluster":
            rows.append((piece.mark, piece.run))
    return rows
