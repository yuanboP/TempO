"""Pre-flight checks run before a plan is handed to the dome."""

MAGNITUDE_LIMIT = 8.0
MIN_SECONDS = 5


def validate_plan(plan, catalog, magnitude_limit=MAGNITUDE_LIMIT):
    records = catalog.resolve_batch(plan.designations())
    problems = []
    for exposure in plan.exposures:
        record = records[exposure.designation]
        if record["magnitude"] > magnitude_limit:
            problems.append(
                "%s: %s is fainter than the limit" % (exposure.label, exposure.designation)
            )
        if exposure.seconds < MIN_SECONDS:
            problems.append("%s: exposure is too short" % exposure.label)
    return problems


def unreachable_filters(plan, installed):
    installed = set(installed)
    return sorted(
        {exposure.filter_name for exposure in plan.exposures} - installed
    )
