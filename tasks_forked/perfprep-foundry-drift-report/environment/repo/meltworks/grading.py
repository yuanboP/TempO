"""Grading heats against a recipe."""

from .recipes import load


def grade_batch(recipe, heats):
    """Verdicts for a run of heats poured to one grade."""
    program = recipe.program()
    return [program.run(heat) for heat in heats]


def certify(recipe, heats):
    """Split a run into the heats that ship and the heats that do not."""
    program = recipe.program()
    shipping = []
    held = []
    for heat in heats:
        verdict = program.run(heat)
        if verdict.status == "accept":
            shipping.append(verdict)
        else:
            held.append(verdict)
    return shipping, held


def breach_counts(recipe, heats):
    """How often each symbol was out of band across a run."""
    program = recipe.program()
    counts = {}
    for heat in heats:
        for symbol in program.run(heat).breaches:
            counts[symbol] = counts.get(symbol, 0) + 1
    return counts


def spot_check(grade_name, heat):
    """Verdict for a single heat against a grade named on the docket."""
    return load(grade_name).program().run(heat)
