BLOCK = """
@dataclass(frozen=True)
class WorklistEntry:
    \"\"\"One run of samples sitting on one instrument.\"\"\"

    instrument: str
    slot: int
    sample_ids: tuple
    dwell_ms: int


def plan_worklist(bench, samples):
    \"\"\"Cut the accepted set into the runs an operator will start.\"\"\"
    entries = []
    next_slot = {}
    for instrument, _priority, members in buckets(samples):
        profile = bench.link_for(instrument).profile
        width = profile.channels
        dwell_ms = profile.dwell_ms
        ids = [member.sample_id for member in members]
        for start in range(0, len(ids), width):
            run = tuple(ids[start:start + width])
            slot = next_slot.get(instrument, 0) + 1
            next_slot[instrument] = slot
            entries.append(
                WorklistEntry(
                    instrument=instrument,
                    slot=slot,
                    sample_ids=run,
                    dwell_ms=dwell_ms * len(run),
                )
            )
    return entries
"""

import io, os, sys

TARGET = os.path.join("assaylab", "worklist.py")

with io.open(TARGET, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def plan_worklist" in source:
    sys.stderr.write("plan_worklist already present in %s\n" % TARGET)
    raise SystemExit(1)

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n\n\n" + BLOCK.lstrip("\n"))

print("patched %s" % TARGET)
