"""Sample drafts and runs used by the tests and the shop floor tooling."""

import random

from .drafts import Draft
from .runs import Pick, Run

DRAFT_SPECS = (
    ("dr-twill", "Broken twill", 8, 320, 16),
    ("dr-satin", "Warp satin", 8, 320, 16),
    ("dr-huck", "Huck lace", 8, 320, 16),
    ("dr-crepe", "Crepe ground", 8, 320, 16),
)


def _build(draft_id, name, shafts, ends, steps, seed):
    rng = random.Random(seed)
    threading = tuple((i + rng.randrange(shafts)) % shafts for i in range(ends))
    tieup = tuple(
        frozenset(s for s in range(shafts) if rng.random() < 0.45 or s == t % shafts)
        for t in range(shafts)
    )
    treadling = tuple(rng.randrange(shafts) for _ in range(steps))
    return Draft(draft_id, name, shafts, threading, tieup, treadling)


def sample_drafts():
    return [
        _build(did, name, shafts, ends, steps, 1000 + i)
        for i, (did, name, shafts, ends, steps) in enumerate(DRAFT_SPECS)
    ]


def sample_run(picks=64, run_id="run-0001", base_tension=12.5):
    drafts = sample_drafts()
    rng = random.Random(7)
    rows = []
    for i in range(picks):
        draft = drafts[i % len(drafts)]
        rows.append(
            Pick(
                index=i,
                draft_id=draft.draft_id,
                step=rng.randrange(len(draft.treadling)),
                shuttle="AB"[i % 2],
            )
        )
    return Run(run_id, rows, base_tension)
