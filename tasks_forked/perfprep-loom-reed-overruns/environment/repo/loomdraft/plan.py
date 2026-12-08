"""Compiling a draft into the plan the loom is dressed from."""

from .geometry import measure_depth, measure_span
from .picks import plan_picks, shaft_load
from .report import heaviest_sections, section_lines
from .spans import SpanTable


class Plan:
    """Everything the weaver needs before dressing the loom."""

    __slots__ = (
        "title",
        "beam",
        "reed_width",
        "depth",
        "picks",
        "sections",
        "heaviest",
        "load",
    )

    def __init__(self, title, beam, reed_width, depth, picks, sections, heaviest, load):
        self.title = title
        self.beam = beam
        self.reed_width = reed_width
        self.depth = depth
        self.picks = picks
        self.sections = sections
        self.heaviest = heaviest
        self.load = load

    def __repr__(self):
        return "Plan(%r, beam=%d, picks=%d)" % (self.title, self.beam, len(self.picks))


def compile_draft(draft, reed_width):
    """Compile ``draft`` for a loom whose reed is ``reed_width`` threads wide."""
    spans = SpanTable.build(draft.root)
    return Plan(
        title=draft.title,
        beam=measure_span(draft.root),
        reed_width=reed_width,
        depth=measure_depth(draft.root),
        picks=plan_picks(draft.root, spans),
        sections=section_lines(draft.root, spans),
        heaviest=heaviest_sections(draft.root, spans),
        load=shaft_load(draft.root, spans),
    )
