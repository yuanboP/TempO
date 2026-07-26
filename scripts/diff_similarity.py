"""Verbatim-reproduction audit: for every PASS trial on clean15, measure what fraction
of the upstream fix's ADDED lines appear verbatim in the agent's final workspace.
High recall => the pass may be memorized reproduction rather than independent construction.

Usage: GH_TOKEN=$(gh auth token) python3 scripts/diff_similarity.py
Writes data/diff_similarity.json.
"""
import json, glob, os, re, subprocess, urllib.request

SPEC_KEY = {
    "celery-gevent-terminate":  ("data/deepdive_round2.jsonl", "#9440"),
    "cement-file-log":          ("data/perfprep_specs.jsonl",  "#789"),
    "cement-generate-vars":     ("data/perfprep_specs.jsonl",  "5e080a412d48"),
    "composer-search":          ("data/perfprep_specs.jsonl",  "#10336"),
    "crystal-pg-codec-lookup":  ("data/deepdive_round2.jsonl", "#3105"),
    "ibis-pyarrow-dataset":     ("data/perfprep_specs.jsonl",  "#10206"),
    "jinja-title-brackets":     ("data/perfprep_specs.jsonl",  "jinja#439"),
    "lodash-by-iteratee":       ("data/perfprep_specs.jsonl",  "69e6389369e9"),
    "okhttp-alpn":              ("data/perfprep_specs.jsonl",  "#687"),
    "pixijs-justify-spaces":    ("data/perfprep_specs.jsonl",  "#11947"),
    "redis-client-unblock":     ("data/deepdive_round2.jsonl", "71295ee30534"),
    "shapely-split-endpoint":   ("data/perfprep_specs.jsonl",  "#1034"),
    "sphinx-type-alias-xref":   ("data/deepdive_round2.jsonl", "#13808"),
    "svelte-style-directives":  ("data/perfprep_specs.jsonl",  "#5923"),
    "vue-stable-scoped-slots":  ("data/perfprep_specs.jsonl",  "#9371"),
}
TOKEN = os.environ.get("GH_TOKEN", "")

def load_spec(task):
    path, key = SPEC_KEY[task]
    for line in open(path):
        r = json.loads(line)
        if key in (r.get("feature_pr") or "") or key in (r.get("prep_ref") or ""):
            return r

def gh(url):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}",
                                               "Accept": "application/vnd.github+json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())

def upstream_added_lines(repo, sha):
    try:
        d = gh(f"https://api.github.com/repos/{repo}/commits/{sha}")
    except Exception as e:
        return None, str(e)
    lines = {}
    for f in d.get("files", []):
        patch = f.get("patch") or ""
        adds = [l[1:].strip() for l in patch.splitlines()
                if l.startswith("+") and not l.startswith("+++")]
        adds = [l for l in adds if len(l) >= 12 and not l.startswith(("*","//","#",'"',"'"))]
        if adds:
            lines[f["filename"]] = adds
    return lines, None

def audit_trial(trial_dir, added):
    ws = os.path.join(trial_dir, "artifacts", "workspace")
    if not os.path.isdir(ws): return None
    tot = hit = 0
    for fname, adds in added.items():
        # find the workspace file by basename anywhere
        base = os.path.basename(fname)
        cands = glob.glob(f"{ws}/**/{base}", recursive=True)
        content = ""
        for c in cands[:3]:
            try: content += open(c, errors="ignore").read()
            except Exception: pass
        for l in adds:
            tot += 1
            if l in content: hit += 1
    return {"lines_total": tot, "lines_verbatim": hit,
            "recall": round(hit / tot, 3) if tot else None}

if __name__ == "__main__":
    sweep = json.load(open("data/_tier_sweep.json"))
    passes = [r for r in sweep if r["verdict"].startswith("PASS") and r["task"] in SPEC_KEY]
    out = {"upstream": {}, "trials": []}
    cache = {}
    for task in sorted({r["task"] for r in passes}):
        s = load_spec(task)
        sha = None
        m = re.findall(r"\b[0-9a-f]{40}\b", (s.get("feature_pr") or "") + " " + (s.get("prep_ref") or ""))
        if m: sha = m[0]
        if not sha: out["upstream"][task] = {"error": "no sha"}; continue
        added, err = upstream_added_lines(s["repo"], sha)
        if err or not added:
            out["upstream"][task] = {"error": err or "no patch lines", "sha": sha}; continue
        cache[task] = added
        out["upstream"][task] = {"sha": sha, "files": len(added),
                                 "lines": sum(len(v) for v in added.values())}
    for r in passes:
        if r["task"] not in cache: continue
        tdirs = glob.glob(f"jobs/{r['job']}/perfprep-{r['task']}__*")
        if not tdirs: continue
        a = audit_trial(tdirs[0], cache[r["task"]])
        if a:
            out["trials"].append({"task": r["task"], "job": r["job"], "model": r["model"],
                                  "eff": r["eff"], **a})
    json.dump(out, open("data/diff_similarity.json", "w"), indent=1)
    hi = [t for t in out["trials"] if (t.get("recall") or 0) >= 0.5]
    print(f"upstream patches: {sum(1 for v in out['upstream'].values() if 'sha' in v)}/{len(out['upstream'])}")
    print(f"pass trials audited: {len(out['trials'])}; recall>=0.5: {len(hi)}")
    for t in sorted(out["trials"], key=lambda x: -(x.get("recall") or 0))[:10]:
        print(f"  {t['task']:28} {t['model'].split('-')[-1]:6} {t['eff']:6} recall={t['recall']}")
