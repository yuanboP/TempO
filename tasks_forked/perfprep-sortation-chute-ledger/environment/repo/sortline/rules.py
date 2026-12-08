"The chute rule chain and its evaluator."

from dataclasses import dataclass, field
from typing import Tuple

_SEPARATORS = " -/._"


@dataclass(frozen=True)
class Rule:
    "Route tags starting with prefix are sent to chute."

    prefix: str
    chute: str


@dataclass(frozen=True)
class RuleChain:
    "An ordered chain of prefix rules plus the fallback chute."

    rules: Tuple[Rule, ...] = field(default_factory=tuple)
    fallback: str = "MANUAL"

    def with_rule(self, rule):
        return RuleChain(rules=self.rules + (rule,), fallback=self.fallback)


def normalise_tag(route_tag):
    "Strip the separators the label printers sprinkle through route tags."
    out = []
    for ch in route_tag:
        if ch in _SEPARATORS:
            continue
        out.append(ch.upper())
    return "".join(out)


def _band(tag):
    "Belt band 0-2, derived from the digits of the normalised tag."
    total = 0
    for ch in tag:
        if ch.isdigit():
            total += int(ch)
        else:
            total += (ord(ch) - 55) % 10
    return total % 3


def evaluate_chute(route_tag, chain):
    "Walk the chain and return the chute code for route_tag."
    tag = normalise_tag(route_tag)
    if not tag:
        return chain.fallback
    best = None
    for rule in chain.rules:
        if not tag.startswith(rule.prefix):
            continue
        if best is None or len(rule.prefix) > len(best.prefix):
            best = rule
    if best is None:
        return chain.fallback
    return "%s-%d" % (best.chute, _band(tag))
