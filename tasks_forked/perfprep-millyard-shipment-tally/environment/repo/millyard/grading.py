"""Putting bands to boards."""

from . import rules


def grade_bundle(bench, band, bundle):
    """The boards in the bundle the band takes."""
    program = bench.program_for(band.rule)
    return [board for board in bundle.boards if program.run(board)]


def reject_list(bench, band, boards):
    """The boards the band passes on."""
    program = bench.program_for(band.rule)
    return [board for board in boards if not program.run(board)]


def band_counts(bench, bands, boards):
    """How many boards each band would take, counted band by band."""
    counts = {}
    for band in bands:
        program = bench.program_for(band.rule)
        counts[band.name] = sum(1 for board in boards if program.run(board))
    return counts


def value_of(bench, band, boards):
    """What the boards the band takes are worth."""
    program = bench.program_for(band.rule)
    total = sum(board.length_ft * band.price_per_ft
                for board in boards if program.run(board))
    return round(total, 2)


def explain(band, board):
    """A line for the day sheet about one band and one board."""
    verdict = "takes" if rules.accepts(band.rule, board) else "passes on"
    return "%s %s %s" % (band.name, verdict, board.tag)
