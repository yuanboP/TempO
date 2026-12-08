"""Applying a mounting plan to a frame."""

from . import model
from . import registry


def apply_plan(frame, plan):
    """Mount, rename and retension strands so ``frame`` satisfies ``plan``."""
    mounted = registry.build_handle_map(frame)
    cursor = registry.next_position(frame)
    touched = []
    for spec in plan.specs:
        key = registry.normalize_handle(spec.handle)
        strand = mounted.get(key)
        if strand is None and spec.supersedes:
            strand = mounted.get(registry.normalize_handle(spec.supersedes))
            if strand is not None:
                strand.handle = key
                mounted[key] = strand
        if strand is None:
            strand = model.Strand(
                handle=key,
                position=cursor,
                tension=spec.tension,
                picks=(model.Pick(row=0, shaft=registry.normalize_handle(spec.shaft)),),
            )
            frame.strands.append(strand)
            mounted[key] = strand
            cursor += 1
        else:
            strand.tension = spec.tension
        touched.append(strand)
    return touched
