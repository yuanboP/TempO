"""Handle bookkeeping for the strands mounted on a frame."""


def normalize_handle(handle):
    """Return the canonical spelling of a strand handle."""
    text = str(handle).strip().upper().replace(" ", "")
    if text.startswith("WARP/"):
        text = text[len("WARP/"):]
    return text


def build_handle_map(frame):
    """Map every handle reachable on ``frame`` to the strand carrying it."""
    table = {}
    for strand in frame.strands:
        key = normalize_handle(strand.handle)
        seated = table.get(key)
        if seated is None or strand.position < seated.position:
            table[key] = strand
    for strand in frame.strands:
        base = normalize_handle(strand.handle)
        for pick in strand.picks:
            table.setdefault(base + "/" + normalize_handle(pick.shaft), strand)
    return table


def strand_for(frame, handle):
    """Return the strand on ``frame`` carrying ``handle``, or None."""
    return build_handle_map(frame).get(normalize_handle(handle))


def next_position(frame):
    """Return the position a newly mounted strand would take."""
    if not frame.strands:
        return 1
    return max(strand.position for strand in frame.strands) + 1
