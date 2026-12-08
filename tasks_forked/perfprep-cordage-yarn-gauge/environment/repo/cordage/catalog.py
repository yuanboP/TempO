from cordage.exceptions import UnknownAlley, UnknownFibre
from cordage.types import Berth, FibreGrade

ALLEYS = (
    Berth("north-alley", hook_span_cm=90, stilling_turn=48, lay="Z"),
    Berth("south-alley", hook_span_cm=75, stilling_turn=36, lay="S"),
    Berth("hemp-walk", hook_span_cm=110, stilling_turn=60, lay="Z"),
    Berth("wire-side", hook_span_cm=140, stilling_turn=24, lay="Z"),
)

FIBRES = (
    FibreGrade("hemp", twist_allowance=0.25),
    FibreGrade("manila", twist_allowance=0.22),
    FibreGrade("sisal", twist_allowance=0.20),
    FibreGrade("coir", twist_allowance=0.18),
)


def alley_spec(alley_id):
    for berth in ALLEYS:
        if berth.name == alley_id:
            return berth
    raise UnknownAlley(alley_id)


def fibre_grade(name):
    for grade in FIBRES:
        if grade.name == name:
            return grade
    raise UnknownFibre(name)


def known_alleys():
    return [berth.name for berth in ALLEYS]
