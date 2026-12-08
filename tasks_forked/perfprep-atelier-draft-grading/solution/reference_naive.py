"""Naive reference: apply with `python3` from the repository root."""

PATH = "atelier/grading.py"

FEATURE = "\n".join([
    '',
    '',
    'def grade_draft(spec, sizes=None, ease=None):',
    '    """Rows for a block drafted for a single order."""',
    '    draft = dict(spec)',
    '    if ease is not None:',
    '        draft["ease"] = ease',
    '    grader = compile_block(draft)',
    '    wanted = list(sizes) if sizes is not None else grader.sizes()',
    '    rows = []',
    '    for size in wanted:',
    '        rows.append({"size": str(size), "points": grader.measurements(size)})',
    '    return rows',
    '',
])

with open(PATH) as handle:
    source = handle.read()

source = source.replace(
    "from .compiler import load_block",
    "from .compiler import compile_block, load_block",
)

with open(PATH, "w") as handle:
    handle.write(source.rstrip("\n") + "\n" + FEATURE)

print("applied naive ->", PATH)
