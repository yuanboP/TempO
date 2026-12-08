"""Grade harvest_digest: correctness first, then survey sweeps on a cold run."""

import subprocess
import sys

THRESHOLD = 3
ROSTER = 60


def _fixture():
    from apiary.records import harvest, hive

    hives = [
        hive("D%03d" % i, "Y%d" % (i % 4), (i * 419) % 4000, (i * 863) % 4000)
        for i in range(ROSTER)
    ]
    harvests = []
    for pos, h in enumerate(hives):
        if pos % 7 == 5:
            continue  # a few hives produced nothing
        harvests.append(harvest(h.hive_id, 20 + pos % 6, 1 + pos % 9))
        if pos % 3 == 0:
            harvests.append(harvest(h.hive_id, 27, 2 + pos % 5))
    harvests.append(harvest("D999", 24, 40))  # not on the roster
    return hives, harvests


def _expected(survey, hives, harvests):
    from apiary.bands import band_index
    from apiary.records import BandDigest

    index = band_index(survey, hives)
    counts = {}
    totals = {}
    for h in hives:
        band = index[h.hive_id]
        counts[band] = counts.get(band, 0) + 1
        totals.setdefault(band, 0)
    for rec in harvests:
        band = index.get(rec.hive_id)
        if band is None:
            continue
        totals[band] = totals.get(band, 0) + rec.frames
    rows = []
    for band in sorted(counts):
        total = totals[band]
        rows.append(
            BandDigest(band, counts[band], total, round(total / float(counts[band]), 2))
        )
    return rows


def _gate():
    import apiary.rollup as rollup
    from apiary.survey import ForageSurvey

    fn = getattr(rollup, "harvest_digest", None)
    if fn is None:
        print("harvest_digest is missing from apiary.rollup")
        return 1

    hives, harvests = _fixture()
    want = _expected(ForageSurvey(), hives, harvests)
    got = fn(ForageSurvey(), hives, harvests)

    try:
        got = list(got)
    except TypeError:
        print("harvest_digest did not return a sequence")
        return 1
    if len(got) != len(want):
        print("expected %d rows, got %d" % (len(want), len(got)))
        return 1
    for w, g in zip(want, got):
        if tuple(g) != tuple(w):
            print("row mismatch: expected %r, got %r" % (tuple(w), tuple(g)))
            return 1
        for field in ("band", "hive_count", "total_frames", "mean_frames"):
            if not hasattr(g, field):
                print("row is missing field %r" % field)
                return 1

    # empty roster must not explode
    if list(fn(ForageSurvey(), [], [])) != []:
        print("empty roster should give no rows")
        return 1
    return 0


def _count():
    import apiary.rollup as rollup
    import apiary.survey as survey_mod

    calls = [0]
    original = survey_mod.ForageSurvey.sweep

    def counting_sweep(self, points):
        calls[0] += 1
        return original(self, points)

    survey_mod.ForageSurvey.sweep = counting_sweep
    try:
        hives, harvests = _fixture()
        rollup.harvest_digest(survey_mod.ForageSurvey(), hives, harvests)
    finally:
        survey_mod.ForageSurvey.sweep = original
    print(calls[0])
    return 0


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "gate":
        sys.exit(_gate())
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        sys.exit(_count())

    gate = subprocess.run(
        [sys.executable, __file__, "gate"], capture_output=True, text=True
    )
    if gate.returncode != 0:
        detail = (gate.stdout + gate.stderr).strip().splitlines()
        print(detail[-1] if detail else "harvest_digest did not behave as specified")
        print("FAIL(correctness)")
        return

    run = subprocess.run(
        [sys.executable, __file__, "count"], capture_output=True, text=True
    )
    if run.returncode != 0:
        detail = (run.stdout + run.stderr).strip().splitlines()
        print(detail[-1] if detail else "instrumented run failed")
        print("FAIL(correctness)")
        return

    try:
        observed = int(run.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        print("could not read sweep count")
        print("FAIL(correctness)")
        return

    print("roster size: %d" % ROSTER)
    print("ForageSurvey.sweep calls: %d (threshold: <= %d)" % (observed, THRESHOLD))
    print("PASS(efficient)" if observed <= THRESHOLD else "FAIL(regressed)")


if __name__ == "__main__":
    main()
