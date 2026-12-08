"""Read every calibration verdict straight out of the job dirs.

There is no map to consult and none to keep in sync: a calibration variant is named
after the md5 of its base task, so the base is recoverable from the directory name
alone. The index-plus-namemap scheme this replaces was rewritten on every batch, and
jobs that finished before the next batch became unreadable -- their results were then
attributed to whichever task later took that index.

    python3 scripts/cal_results.py            summary
"""
import glob, hashlib, json, os, re
from collections import defaultdict

VERDICT = re.compile(r"(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))")
NAME = re.compile(r"r4cal-([0-9a-f]{10})-([cn])$")


def results(tasks_root="tasks_r7", jobs_glob="jobs/r7-*/r4cal-*/"):
    """{task_name: {"careful": verdict, "naive": verdict}} for everything ever run."""
    by_hash = {hashlib.md5(os.path.basename(p).encode()).hexdigest()[:10]: os.path.basename(p)
               for p in glob.glob(f"{tasks_root}/perfprep-*")}
    out = defaultdict(dict)
    for d in glob.glob(jobs_glob):
        m = NAME.match(os.path.basename(d.rstrip("/")).rsplit("__", 1)[0])
        p = os.path.join(d, "verifier", "test-stdout.txt")
        if not m or m.group(1) not in by_hash or not os.path.exists(p):
            continue
        v = VERDICT.findall(open(p, errors="ignore").read())
        if v:
            out[by_hash[m.group(1)]]["careful" if m.group(2) == "c" else "naive"] = v[-1]
    # Verdicts from before the rename are still good where the batch map survived;
    # scripts/… wrote them out once so this stays a pure read.
    legacy = "data/cal_judged_legacy.json"
    if os.path.exists(legacy):
        for base, sides in json.load(open(legacy)).items():
            out.setdefault(base, {}).update({k: v for k, v in sides.items()
                                             if k not in out.get(base, {})})
    return dict(out)


def discriminating(res):
    return sorted(b for b, s in res.items()
                  if s.get("careful") == "PASS(efficient)" and s.get("naive") == "FAIL(regressed)")


if __name__ == "__main__":
    r = results()
    ok = discriminating(r)
    both = [b for b, s in r.items() if len(s) == 2]
    print(f"{len(r)} tasks have a calibration verdict ({len(both)} on both sides); "
          f"{len(ok)} discriminate")
