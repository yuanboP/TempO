"""Deploy time checks over a tariff table.

These run once when a new table is published, not while rating.
"""

from __future__ import annotations

from . import selectors


def unmatched_examples(rules):
    """Codes of rules whose selector does not match their own example lane."""
    broken = []
    for rule in rules:
        origin, destination = rule.example
        if not selectors.selector_matches(rule.selector, origin, destination):
            broken.append(rule.code)
    return broken


def duplicate_codes(rules):
    """Codes that appear more than once in the table."""
    seen = {}
    for rule in rules:
        seen[rule.code] = seen.get(rule.code, 0) + 1
    return sorted(code for code, count in seen.items() if count > 1)


def malformed_selectors(rules):
    """Codes whose selector cannot be compiled at all."""
    broken = []
    for rule in rules:
        try:
            selectors.compile_selector(rule.selector)
        except ValueError:
            broken.append(rule.code)
    return broken
