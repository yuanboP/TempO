"""Config time checks run when a rule table is edited."""

from .pattern import PatternError, compile_pattern, normalize_address


def check_specs(records):
    """Report ``(rule_id, message)`` for every record whose spec is broken."""
    problems = []
    for rule_id, spec in records:
        try:
            compile_pattern(spec)
        except PatternError as exc:
            problems.append((rule_id, str(exc)))
    return problems


def rejected_examples(spec, examples):
    """Which of the sample addresses the spec refuses."""
    matcher = compile_pattern(spec)
    return [ex for ex in examples if matcher.match(normalize_address(ex)) is None]


def shared_fields(specs):
    """Capture names present in every one of the given specs."""
    matchers = [compile_pattern(spec) for spec in specs]
    if not matchers:
        return set()
    common = set(matchers[0].fields)
    for matcher in matchers[1:]:
        common &= set(matcher.fields)
    return common
