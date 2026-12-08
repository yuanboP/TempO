"""Shift-level rollups over graded heats."""

from .grading import breach_counts, certify, grade_batch, spot_check
from .recipes import load

STATUSES = ("accept", "rework", "reject")


def shift_summary(recipe, heats):
    """Verdict-status counts for one grade over one shift."""
    tally = {status: 0 for status in STATUSES}
    for verdict in grade_batch(recipe, heats):
        tally[verdict.status] += 1
    return tally


def worst_heats(recipe, heats, limit=3):
    """Heat ids carrying the largest deviation, worst first."""
    program = recipe.program()
    scored = [program.run(heat) for heat in heats]
    scored.sort(key=lambda verdict: (-verdict.score, verdict.heat_id))
    return [verdict.heat_id for verdict in scored[:limit]]


def rework_queue(grade_name, heats):
    """Heat ids needing rework for the grade named on the shift docket."""
    recipe = load(grade_name)
    program = recipe.program()
    return [
        verdict.heat_id
        for verdict in (program.run(heat) for heat in heats)
        if verdict.status == "rework"
    ]


def offending_symbols(grade_name, heats):
    """Symbols that went out of band on this shift, most frequent first."""
    counts = breach_counts(load(grade_name), heats)
    return [symbol for symbol, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]


def docket_line(recipe, heats):
    """One printable line for the shift docket."""
    shipping, held = certify(recipe, heats)
    return "%s: %d shipping, %d held" % (recipe.name, len(shipping), len(held))


def single_heat_note(grade_name, heat):
    """Docket note for a heat pulled aside on the floor."""
    verdict = spot_check(grade_name, heat)
    if verdict.status == "accept":
        return "%s clears %s" % (verdict.heat_id, grade_name)
    return "%s %s on %s" % (verdict.heat_id, verdict.status, "/".join(verdict.breaches))
