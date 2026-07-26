"""Compare pass rate + timing across job dirs."""
import json, sys, glob, os

def summarize(job):
    results = glob.glob(f"jobs/{job}/*/result.json")
    n = len(results); rewards = []; durs = []
    for r in results:
        try:
            d = json.load(open(r))
            rw = d.get("reward")
            if rw is None:
                rd = os.path.join(os.path.dirname(r), "..", "verifier", "reward.txt")
            rewards.append(float(d.get("reward", 0)) if d.get("reward") is not None else None)
        except Exception: pass
    # reward.txt fallback
    rtxt = glob.glob(f"jobs/{job}/*/verifier/reward.txt")
    scored = []
    for f in rtxt:
        try:
            v = open(f).read().strip()
            if v != "": scored.append(float(v))
        except Exception: pass
    passed = sum(1 for x in scored if x >= 1.0)
    return n, len(scored), passed

for job in sys.argv[1:]:
    n, scored, passed = summarize(job)
    pr = f"{passed/scored:.1%}" if scored else "n/a"
    print(f"{job:16s} tasks_done={n:3d} scored={scored:3d} pass={passed:3d} pass_rate={pr}")
