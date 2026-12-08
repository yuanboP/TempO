"""Turns a grade recipe into a runnable check program."""

from dataclasses import dataclass

from . import elements


@dataclass(frozen=True)
class Verdict:
    heat_id: str
    grade: str
    status: str
    score: float
    breaches: tuple


@dataclass(frozen=True)
class Check:
    symbol: str
    formula: tuple
    low: object
    high: object
    weight: float


class Program:
    """A resolved, ordered set of checks bound to one grade."""

    def __init__(self, grade, checks, symbols):
        self.grade = grade
        self.checks = checks
        self.symbols = symbols

    def canonical_assay(self, heat):
        assay = {}
        for name, value in heat.assay.items():
            assay[self.symbols.get(str(name).lower(), str(name))] = float(value)
        return assay

    def measure(self, assay, check):
        if check.formula:
            total = 0.0
            for symbol, factor in check.formula:
                total += assay.get(symbol, 0.0) * factor
            return total
        return assay.get(check.symbol, 0.0)

    def run(self, heat):
        assay = self.canonical_assay(heat)
        breaches = []
        score = 0.0
        for check in self.checks:
            value = self.measure(assay, check)
            if check.low is not None and value < check.low:
                gap, bound = check.low - value, check.low
            elif check.high is not None and value > check.high:
                gap, bound = value - check.high, check.high
            else:
                continue
            breaches.append(check.symbol)
            score += check.weight * gap / max(abs(bound), 0.01)
        if not breaches:
            status = "accept"
        elif score <= 1.0:
            status = "rework"
        else:
            status = "reject"
        return Verdict(heat.heat_id, self.grade, status, round(score, 6), tuple(breaches))

    def symbols_checked(self):
        return tuple(check.symbol for check in self.checks)


def _expand(rules, families):
    """Family rules become one rule per member element."""
    expanded = []
    for rule in rules:
        family = rule.get("family")
        if family is None:
            expanded.append(dict(rule))
            continue
        for symbol in families[family]:
            member = dict(rule)
            member.pop("family")
            member["symbol"] = symbol
            expanded.append(member)
    return expanded


def _resolve(rule, symbols):
    raw = str(rule.get("symbol"))
    weight = float(rule.get("weight", 1.0))
    formula = rule.get("formula")
    if formula:
        bound = tuple(
            (symbols.get(str(name).lower(), str(name)), float(factor))
            for name, factor in formula
        )
        return Check(raw, bound, rule.get("min"), rule.get("max"), weight)
    return Check(symbols.get(raw.lower(), raw), (), rule.get("min"), rule.get("max"), weight)


def _order(checks):
    """Plain element bands settle before anything derived from them."""
    return sorted(checks, key=lambda check: (1 if check.formula else 0, check.symbol))


def compile_recipe(recipe):
    symbols = elements.symbol_table()
    families = elements.family_table()
    expanded = _expand(recipe.rules, families)
    checks = tuple(_order([_resolve(rule, symbols) for rule in expanded]))
    return Program(recipe.name, checks, symbols)
