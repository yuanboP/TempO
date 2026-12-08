"""Grade a patch that adds assaylab.worklist.plan_worklist.

Run with ``python3`` from the repository root.  Prints the observed handshake
count and the threshold, then exactly one verdict line.
"""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 6

INSTRUMENTS = [("UV-401", 8, 40), ("IC-224", 6, 75), ("AA-118", 4, 105)]
BANDS = [7, 6, 5, 4, 3, 2, 1, 0]


def build_samples(Sample):
    rows = []
    for band in BANDS:
        for position, (code, _channels, _dwell) in enumerate(INSTRUMENTS):
            for index in range(5):
                rows.append(
                    Sample(
                        sample_id="S-%02d-%d-%d" % (band, position, index),
                        instrument=code,
                        matrix="aqueous",
                        priority=band,
                    )
                )
    # Interleave so no instrument's samples are contiguous.
    rows.sort(key=lambda item: (item.sample_id[-1], item.sample_id))
    return rows


def expected_plan(samples):
    widths = {code: channels for code, channels, _ in INSTRUMENTS}
    dwells = {code: dwell for code, _, dwell in INSTRUMENTS}
    seen = []
    grouped = {}
    for sample in samples:
        if sample.instrument not in grouped:
            grouped[sample.instrument] = {}
            seen.append(sample.instrument)
        grouped[sample.instrument].setdefault(sample.priority, []).append(sample)
    plan = []
    for code in seen:
        slot = 0
        for priority in sorted(grouped[code], reverse=True):
            ids = sorted(item.sample_id for item in grouped[code][priority])
            width = widths[code]
            for start in range(0, len(ids), width):
                run = tuple(ids[start:start + width])
                slot += 1
                plan.append((code, slot, run, dwells[code] * len(run)))
    return plan


def as_tuples(entries):
    out = []
    for entry in entries:
        out.append(
            (
                entry.instrument,
                int(entry.slot),
                tuple(entry.sample_ids),
                int(entry.dwell_ms),
            )
        )
    return out


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    raise SystemExit(1)


def main():
    try:
        from assaylab import link as link_module
        from assaylab.bench import Bench
        from assaylab.samples import Sample
        from assaylab import worklist as worklist_module
    except Exception:
        fail("correctness", "import failed\n" + traceback.format_exc())

    plan_worklist = getattr(worklist_module, "plan_worklist", None)
    if plan_worklist is None:
        fail("correctness", "assaylab.worklist.plan_worklist is missing")
    if getattr(worklist_module, "WorklistEntry", None) is None:
        fail("correctness", "assaylab.worklist.WorklistEntry is missing")

    # ---- functional gate -------------------------------------------------
    samples = build_samples(Sample)
    try:
        observed = as_tuples(plan_worklist(Bench(), samples))
    except Exception:
        fail("correctness", "plan_worklist raised\n" + traceback.format_exc())

    wanted = expected_plan(samples)
    if observed != wanted:
        detail = ["plan mismatch", "  expected %d entries, got %d" % (len(wanted), len(observed))]
        for index in range(min(len(wanted), len(observed))):
            if wanted[index] != observed[index]:
                detail.append("  first difference at index %d" % index)
                detail.append("    expected %r" % (wanted[index],))
                detail.append("    observed %r" % (observed[index],))
                break
        fail("correctness", "\n".join(detail))

    try:
        if list(plan_worklist(Bench(), [])) != []:
            fail("correctness", "plan_worklist(bench, []) did not return []")
    except SystemExit:
        raise
    except Exception:
        fail("correctness", "plan_worklist on an empty set raised\n" + traceback.format_exc())

    smaller = [item for item in samples if item.instrument == "AA-118"][:5]
    try:
        small_plan = as_tuples(plan_worklist(Bench(), smaller))
    except Exception:
        fail("correctness", "plan_worklist raised on a single instrument\n" + traceback.format_exc())
    if small_plan != expected_plan(smaller):
        fail("correctness", "single-instrument plan mismatch: %r" % (small_plan,))

    # ---- cost gate -------------------------------------------------------
    counter = {"n": 0}
    original = link_module.perform_handshake

    def counting_handshake(code, *args, **kwargs):
        counter["n"] += 1
        return original(code, *args, **kwargs)

    link_module.perform_handshake = counting_handshake
    try:
        bench = Bench()
        plan_worklist(bench, samples)
    except Exception:
        link_module.perform_handshake = original
        fail("correctness", "instrumented run raised\n" + traceback.format_exc())
    finally:
        link_module.perform_handshake = original

    count = counter["n"]
    print("samples=%d buckets=%d instruments=%d" % (len(samples), len(BANDS) * len(INSTRUMENTS), len(INSTRUMENTS)))
    print("handshakes=%d threshold=%d" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
