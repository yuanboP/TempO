"""Apply the careful reference implementation of run_worklist."""

BLOCK = '\n\n@dataclass(frozen=True)\nclass WorklistReport:\n    """Outcome of taking a worklist all the way through a profile."""\n\n    profile: str\n    readings: tuple\n    flagged: tuple\n    mean_concentration: float\n\n\ndef _assemble(profile, readings):\n    readings = tuple(readings)\n    clean = [reading for reading in readings if reading.flag == "ok"]\n    flagged = tuple(\n        sorted(reading.sample_id for reading in readings if reading.flag != "ok")\n    )\n    if clean:\n        mean = round(sum(r.concentration for r in clean) / len(clean), 4)\n    else:\n        mean = 0.0\n    return WorklistReport(profile, readings, flagged, mean)\n\n\ndef run_worklist(rows, profile):\n    """Read every entry of a worklist and summarise the outcome."""\n    entries = parse_worklist(rows)\n    with Bench.open(profile) as bench:\n        readings = [bench.measure(entry) for entry in entries]\n    return _assemble(profile, readings)\n'

IMPORT_OLD = 'from .bench import measure_sample'

IMPORT_NEW = 'from .bench import Bench, measure_sample'


def main():
    path = "assaykit/worklist.py"
    with open(path) as handle:
        text = handle.read()
    if IMPORT_NEW:
        text = text.replace(IMPORT_OLD, IMPORT_NEW)
    with open(path, "w") as handle:
        handle.write(text + BLOCK)

    init = "assaykit/__init__.py"
    with open(init) as handle:
        text = handle.read()
    text = text.replace(
        "    WorklistError,\n    WorklistStats,",
        "    WorklistError,\n    WorklistReport,\n    WorklistStats,",
    )
    text = text.replace(
        "    parse_worklist,\n    spot_check,",
        "    parse_worklist,\n    run_worklist,\n    spot_check,",
    )
    text = text.replace(
        '    "WorklistError",\n',
        '    "WorklistError",\n    "WorklistReport",\n',
    )
    text = text.replace(
        '    "run_replicates",\n',
        '    "run_replicates",\n    "run_worklist",\n',
    )
    with open(init, "w") as handle:
        handle.write(text)


main()
