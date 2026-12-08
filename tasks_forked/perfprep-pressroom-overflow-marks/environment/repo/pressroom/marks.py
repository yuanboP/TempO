"""Register marks drawn on the imposed sheet."""


def trim_marks(run):
    block = run.sheet.block("body")
    return [
        ("trim", 0, 0),
        ("trim", block["width"], 0),
        ("trim", 0, block["height"]),
        ("trim", block["width"], block["height"]),
    ]


def fold_marks(run):
    block = run.sheet.block("body")
    mid = block["height"] // 2
    return [("fold", 0, mid), ("fold", block["width"], mid)]


def baseline_marks(run):
    block = run.sheet.block("body")
    return [("baseline", 0, block["leading"] * step) for step in range(1, block["baselines"] + 1)]
