"""Benches: a compiled grade rulebook with a parcel run past it."""

from . import rulebook
from .models import Parcel, Verdict


class UnknownGrade(KeyError):
    pass


class Bench:
    """A stand set up to grade parcels of one particular feed grade."""

    def __init__(self, grade_code, raw_rules):
        self.grade_code = grade_code
        self.rulebook = rulebook.compile_rulebook(grade_code, raw_rules)

    def evaluate(self, parcel: Parcel) -> Verdict:
        matched = [
            rule
            for rule in self.rulebook.rules
            if rule.holds_for(parcel.assays.get(rule.field, 0.0))
        ]
        flags = tuple(sorted({rule.code for rule in matched}))
        status = "hold" if any(r.severity == "hold" for r in matched) else "clear"
        weight = sum(self.rulebook.rung(rule) for rule in matched)
        score = round(weight / max(1, len(self.rulebook.rules)), 4)
        return Verdict(
            parcel_id=parcel.parcel_id,
            grade_code=parcel.grade_code,
            status=status,
            flags=flags,
            score=score,
        )

    def __repr__(self):
        return "<Bench %s rules=%d>" % (self.grade_code, len(self.rulebook.rules))


class BenchPool:
    """The stands standing on the assay floor for the length of a shift."""

    def __init__(self, catalogue):
        self._catalogue = catalogue
        self._stands = {}

    def bench(self, grade_code) -> Bench:
        stand = self._stands.get(grade_code)
        if stand is None:
            try:
                raw_rules = self._catalogue[grade_code]
            except KeyError:
                raise UnknownGrade(grade_code)
            stand = Bench(grade_code, raw_rules)
            self._stands[grade_code] = stand
        return stand

    def standing(self):
        return sorted(self._stands)
