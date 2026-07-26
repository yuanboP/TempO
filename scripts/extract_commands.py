"""Extract & normalize unique command templates from local trajectories.
Emits data/cmd_templates.jsonl: one row per unique template with frequency and
the declared durations seen for it (so we can compare declared vs expected)."""
import json, glob, re, os
from collections import defaultdict

def template(ks):
    """Normalize a command's first line into a template: strip paths/args/hashes/numbers."""
    line = ks.strip().split("\n")[0].strip()
    if not line: return None
    t = line
    t = re.sub(r'/[^\s]+', '/PATH', t)              # absolute paths
    t = re.sub(r'\b[0-9a-f]{7,40}\b', 'HASH', t)     # hashes
    t = re.sub(r'\b\d+\b', 'N', t)                   # numbers
    t = re.sub(r'"[^"]*"', 'STR', t)                 # quoted strings
    t = re.sub(r"'[^']*'", 'STR', t)
    t = re.sub(r'\s+', ' ', t)
    return t[:120]

def gather(job_glob, source):
    tpl = defaultdict(lambda: {"count": 0, "declared": [], "example": "", "source": source})
    for f in glob.glob(job_glob):
        for s in json.load(open(f)).get("steps", []):
            for tc in (s.get("tool_calls") or []):
                ks = tc.get("arguments", {}).get("keystrokes", "")
                d = tc.get("arguments", {}).get("duration")
                t = template(ks)
                if not t or ks.strip().strip('\n') == "": continue
                rec = tpl[t]
                rec["count"] += 1
                if d is not None: rec["declared"].append(d)
                if not rec["example"]: rec["example"] = ks.strip().split("\n")[0][:100]
    return tpl

if __name__ == "__main__":
    allt = defaultdict(lambda: {"count": 0, "declared": [], "example": "", "sources": set()})
    for jg, src in [("jobs/kindle-full/*/agent/trajectory.json", "kindle"),
                    ("jobs/opus48-full/*/agent/trajectory.json", "opus48")]:
        for t, rec in gather(jg, src).items():
            a = allt[t]
            a["count"] += rec["count"]
            a["declared"] += rec["declared"]
            a["sources"].add(src)
            if not a["example"]: a["example"] = rec["example"]
    rows = []
    for t, rec in sorted(allt.items(), key=lambda x: -x[1]["count"]):
        decl = rec["declared"]
        rows.append({"template": t, "example": rec["example"], "count": rec["count"],
                     "sources": sorted(rec["sources"]),
                     "declared_median": sorted(decl)[len(decl)//2] if decl else None,
                     "declared_min": min(decl) if decl else None,
                     "declared_max": max(decl) if decl else None})
    with open("data/cmd_templates.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    print(f"unique templates: {len(rows)}  (total command instances: {sum(r['count'] for r in rows)})")
    print("top 15:")
    for r in rows[:15]:
        print(f"  {r['count']:>4}x decl~{r['declared_median']}s  {r['template'][:70]}")
