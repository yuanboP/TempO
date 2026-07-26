"""Build the watershed analysis from data/cmd_records.jsonl.
declared vs expected duration, two-part waste threshold, per-command zones."""
import json, math
from collections import defaultdict

# expected_class -> representative actual seconds (geometric-ish midpoints)
CLASS_S = {"instant": 0.3, "seconds": 4.0, "tens": 25.0, "minutes": 150.0}
K = 3.0          # ratio threshold: >Kx error to count
FLOOR = 10.0     # absolute wasted seconds floor

def load():
    cmds = []
    for l in open("data/cmd_records.jsonl"):
        r = json.loads(l); d = r.get("data")
        if not d or "commands" not in d: continue
        model = d.get("model") or r["submission"].split("__")[-1]
        for c in d["commands"]:
            decl = c.get("declared"); ec = c.get("expected_class"); nw = c.get("needed_wait", 0) or 0
            if decl is None or ec not in CLASS_S: continue  # skip "variable"
            cmds.append({"model": model, "declared": float(decl),
                         "actual_est": CLASS_S[ec], "expected_class": ec, "needed_wait": int(nw)})
    return cmds

def zone(c):
    d, a = c["declared"], c["actual_est"]
    # underestimate is confirmed by needed_wait regardless of class estimate
    if c["needed_wait"] > 0:
        return "under"
    ratio = d / a
    wasted = d - a  # harness sleeps declared; over-declare wastes (declared-actual)
    if ratio > K and wasted > FLOOR:
        return "over"
    return "ok"

if __name__ == "__main__":
    cmds = load()
    n = len(cmds)
    print(f"total classified commands: {n}\n")
    by_model = defaultdict(list)
    for c in cmds: by_model[c["model"]].append(c)

    print(f"watershed: ratio>{K}x AND wasted>{FLOOR}s  (small errors = OK)\n")
    print(f"{'model':26s} {'n':>5} {'over%':>6} {'ok%':>6} {'under%':>7}")
    print("-" * 54)
    def line(name, cs):
        z = [zone(c) for c in cs]
        n = len(z)
        o = 100 * z.count("over") / n; k = 100 * z.count("ok") / n; u = 100 * z.count("under") / n
        print(f"{name:26s} {n:>5} {o:>6.0f} {k:>6.0f} {u:>7.0f}")
    line("ALL", cmds)
    print()
    for m in sorted(by_model):
        line(m, by_model[m])

    # dump per-command for plotting
    with open("data/watershed_points.jsonl", "w") as f:
        for c in cmds:
            f.write(json.dumps({**c, "zone": zone(c)}) + "\n")
    print("\nper-command points -> data/watershed_points.jsonl")
