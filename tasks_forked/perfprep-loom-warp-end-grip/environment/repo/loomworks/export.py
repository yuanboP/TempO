"""Plain text renderings of a draft, for pinning above the loom."""


def grid_text(draft):
    """The interlacement drawn one line per pick, first pick at the top."""
    frame = draft.interlacement()
    return "\n".join(
        "".join("#" if up else "." for up in row) for row in frame.grid
    )


def summary_text(draft):
    """A short header for a printed draft."""
    frame = draft.interlacement()
    lines = [
        "%s" % draft.name,
        "%d ends on %d shafts, %d picks on %d treadles"
        % (draft.ends, draft.shafts, draft.picks, draft.treadles),
        "warp face %d of %d cells" % (sum(frame.up_counts), frame.ends * frame.picks),
    ]
    return "\n".join(lines)


def write_sheet(draft, path):
    """Write the summary and the grid to *path*."""
    with open(path, "w") as handle:
        handle.write(summary_text(draft))
        handle.write("\n\n")
        handle.write(grid_text(draft))
        handle.write("\n")
