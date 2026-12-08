"""Turn a manifold into a pulse plan."""

from dataclasses import dataclass, field

from . import hydraulics
from . import staging


@dataclass
class Segment:
    """A tapping point together with the pulse count it was given."""

    node: object
    stages: int
    children: list = field(default_factory=list)

    @property
    def staged(self):
        return self.stages > 1


def build_plan(root, capacity):
    draws = hydraulics.survey(root)
    return _segment(root, draws, capacity)


def _segment(node, draws, capacity):
    return Segment(
        node=node,
        stages=staging.stages_for(node, draws, capacity),
        children=[_segment(child, draws, capacity) for child in node.children],
    )


def segments(plan):
    yield plan
    for child in plan.children:
        for segment in segments(child):
            yield segment


def staged_keys(plan):
    return [segment.node.key for segment in segments(plan) if segment.staged]


def pulse_total(plan):
    return sum(segment.stages for segment in segments(plan))
