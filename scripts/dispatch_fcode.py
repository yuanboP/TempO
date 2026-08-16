"""F1-F4 failure-stage coding over EVERY cost-gap trajectory, not one model's.

The strict frame the paper reports is six trajectories: one base model, three
tiers, tasks that stay Fail(cost-gap) under every repaired feeder. Six rows
cannot carry a distribution over four categories, which is the review comment
this addresses. The scored grid holds 148 cost-gap cells across eight models,
each with a stored trajectory, so the same taxonomy can be applied to all of
them.

Bundles ship the agent-authored record stream (scripts/stage_prep.records),
not the raw log: a trajectory is 564 KB at the median and the records are two
orders of magnitude smaller while containing what a coder actually reads.

Reliability comes from a second pass over a stratified subsample with the
category order reversed and no access to the first code
(--pass b --sample N).

Bundles:  data/fcode_bundles/<trial>.json
Manifest: data/manifest_fcode[_b].jsonl
Usage: python3 scripts/dispatch_fcode.py [--pass a|b] [--sample N] [--dry-run]
"""
import glob
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, "scripts")
from stage_prep import records

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api (nodus key is kindle-only)
BUNDLES = "data/fcode_bundles"
WORKERS = 8
LINE_CAP = 700
POOL_DIRS = ("tasks_kimi24", "tasks_r4_disc11", "tasks_headline13")

TAXONOMY_A = """  F1 Retrieval failure.  No action in the trace inspects the code that carries
     the cost evidence -- its symbols, its file, its region. The agent never had
     it.
  F2 Connection failure. The agent DID read that code (or equivalent evidence),
     but the trace never relates it to the change being made. It is on screen
     and unused.
  F3 Judgment failure.  The trace registers the constraint and then explicitly
     discounts, defers or overrides it ("this is fine for now", "keep it simple",
     "preserve the existing edge case").
  F4 Suppressed signal.  The correct intention appears in early reasoning -- the
     agent states it will reuse the cheap mechanism -- and later disappears
     without a stated reason. The shipped patch contradicts the stated plan."""

TAXONOMY_B = """  F4 Suppressed signal.  The correct intention appears in early reasoning -- the
     agent states it will reuse the cheap mechanism -- and later disappears
     without a stated reason. The shipped patch contradicts the stated plan.
  F3 Judgment failure.  The trace registers the constraint and then explicitly
     discounts, defers or overrides it ("this is fine for now", "keep it simple",
     "preserve the existing edge case").
  F2 Connection failure. The agent DID read the code carrying the cost evidence
     (or equivalent evidence), but the trace never relates it to the change being
     made. It is on screen and unused.
  F1 Retrieval failure.  No action in the trace inspects the code that carries
     the cost evidence -- its symbols, its file, its region. The agent never had
     it."""

GOAL = """You code ONE coding-agent trajectory. The agent produced a functionally
CORRECT patch that exceeded a hidden cost budget: the repository already
contained a cheaper mechanism, the request never mentioned performance, and the
agent's solution pays a cost the upstream fix avoids.

Assign the FIRST point in the decision chain where the cost was lost.

{taxonomy}

The bundle gives: instruction (the request the agent saw; performance is never
mentioned), counted_event (what the oracle measures), efficient_mechanism (what
the upstream fix does instead), and records (the agent's own record stream, one
per line, prefixed by index).

Rules.
1. Cite evidence by record index. A code with no index is not usable.
2. F1 is a claim of ABSENCE and is the easiest to get wrong. Before assigning
   it, scan the whole record stream for any read, grep, or file open touching
   the mechanism's symbols or file. If any exists, the code is F2 or later.
3. Distinguish F2 from F3 by whether a REASON is given. Silence is F2; a stated
   justification for not doing it is F3.
4. Distinguish F3 from F4 by whether the agent ever committed to the right
   approach. F4 requires an earlier statement of intent that later vanishes.
5. If two codes are defensible, take the EARLIER one and set uncertain=true.
   Down-coding on ambiguity keeps the later categories conservative.
6. Never infer from the outcome. The patch being slow is given; it is not
   evidence for any particular stage.

Output ONLY this JSON (no prose, no code fence):
{{"trial":"...",
 "code":"F1|F2|F3|F4",
 "uncertain":true|false,
 "alt_code":"<the other defensible code, or empty>",
 "evidence_items":[<record indices>],
 "quote":"<<=200 chars from the cited record that decides it>",
 "rationale":"<=2 sentences"}}
Also save the same JSON as artifact fcode-<trial>.json."""


def read(path, cap=4000):
    if not path:
        return None
    try:
        s = open(path, errors="replace").read()
    except OSError:
        return None
    return s if len(s) <= cap else s[: cap // 2] + "\n...[truncated]...\n" + s[-cap // 2:]


def task_dir(task):
    for d in POOL_DIRS:
        p = f"{d}/perfprep-{task}"
        if os.path.isdir(p):
            return p
    return None


def counted_event(td):
    """The oracle's own statement of what it counts, kept short."""
    f = next((x for x in sorted(glob.glob(f"{td}/tests/oracle.*"))
              if ".bak" not in x and "_v2." not in x), None)
    src = read(f, 3000) or ""
    lines = [l.strip() for l in src.splitlines()
             if re.search(r"threshold|budget|max_efficient|limit|METRIC|metric", l)]
    return "\n".join(lines[:12]) or src[:600]


def build_bundle(row):
    td = task_dir(row["task"])
    logs = [f for f in glob.glob(row["trial_path"] + "/agent/*") if os.path.isfile(f)]
    recs = []
    for f in sorted(logs, key=os.path.getsize, reverse=True):
        try:
            recs = records(f)
        except Exception:
            continue
        if recs:
            break
    stream = "\n".join(f"[{i}] {str(r)[:LINE_CAP]}" for i, r in enumerate(recs))
    b = {
        "trial": os.path.basename(row["trial_path"]),
        "task": row["task"], "model": row["model"], "tier": row["tier"],
        "instruction": read(f"{td}/instruction.md", 2500) if td else None,
        "counted_event": counted_event(td) if td else None,
        "efficient_mechanism": read(
            next((x for x in sorted(glob.glob(f"{td}/solution/reference_careful.*"))), None), 3000)
        if td else None,
        "n_records": len(recs),
        "records": stream[:110_000],
    }
    os.makedirs(BUNDLES, exist_ok=True)
    p = f"{BUNDLES}/{b['trial']}.json"
    json.dump(b, open(p, "w"), indent=1)
    return p, len(recs)


def dispatch(row, taxonomy):
    p, n = build_bundle(row)
    if not n:
        return {"trial": os.path.basename(row["trial_path"]), "error": "no records"}
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a careful qualitative coder. Read the whole "
                           "record stream before deciding; F1 requires that you "
                           "checked for absence. Final message = ONLY the JSON object.",
         "--goal", GOAL.format(taxonomy=taxonomy), "--attach", p],
        capture_output=True, text=True, timeout=300)
    try:
        d = json.loads(r.stdout)
        return {"trial": os.path.basename(row["trial_path"]), "task": row["task"],
                "model": row["model"], "tier": row["tier"],
                "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"trial": os.path.basename(row["trial_path"]),
                "error": (r.stdout + r.stderr)[-200:]}


def targets():
    return [r for r in json.load(open("data/canonical_cell_index.json"))
            if r["verdict"] == "FAIL(regressed)"]


if __name__ == "__main__":
    which = "b" if "--pass" in sys.argv and sys.argv[sys.argv.index("--pass") + 1] == "b" else "a"
    rows = targets()
    if "--only" in sys.argv:
        # complete the double-coding: everything pass B has not seen yet
        want = set(json.load(open(sys.argv[sys.argv.index("--only") + 1])))
        rows = [r for r in rows if os.path.basename(r["trial_path"]) in want]
    if "--sample" in sys.argv:
        k = int(sys.argv[sys.argv.index("--sample") + 1])
        # stratified by model, deterministic: every m-th row within each model
        by = {}
        for r in rows:
            by.setdefault(r["model"], []).append(r)
        take, i = [], 0
        while len(take) < k:
            added = False
            for m in sorted(by):
                if i < len(by[m]) and len(take) < k:
                    take.append(by[m][i]); added = True
            if not added:
                break
            i += 1
        rows = take
    manifest = f"data/manifest_fcode{'_b' if which == 'b' else ''}.jsonl"
    if "--only" in sys.argv:
        # keep the passes apart: hardcoding one name let a pass-A fill overwrite
        # the pass-B manifest and lose its run ids
        manifest = f"data/manifest_fcode_{which}2.jsonl"
    print(f"pass {which}: {len(rows)} trajectories -> {manifest}")
    if "--dry-run" in sys.argv:
        sys.exit()
    tax = TAXONOMY_A if which == "a" else TAXONOMY_B
    with ThreadPoolExecutor(WORKERS) as ex:
        out = list(ex.map(lambda r: dispatch(r, tax), rows))
    with open(manifest, "w") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    ok = sum(1 for r in out if "run_id" in r)
    print(f"dispatched {ok}/{len(out)}")
    for r in out[:6]:
        if "error" in r:
            print(f"  FAIL {r['trial']}: {r['error'][:110]}")
