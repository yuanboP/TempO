"""R5 recovery: rescue the tasks the R4 pipeline rejected for the wrong reason.

R4 turned 163 candidates into 15 usable tasks. Two audits already identified where
that yield was lost to the pipeline rather than to the candidates:

  6 tasks the verdict audit marked FIX_ORACLE -- the oracle was pinned to a
    reference API or message and rejected a legitimate solution
  6 tasks the why-easy audit found were real traps after all, having been dropped
    for looking easy

Recovering a task costs one agent. Mining a replacement costs roughly eleven
candidates at the R4 yield, plus a build and a calibration. So this runs first.

Each lane gets one task, the audit's own evidence for it, and its shipped oracle,
and is asked for a concrete repair -- not a judgement that a repair is possible.

Harvest: python3 scripts/dispatch_r5_recovery.py --harvest
"""
import glob, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex + kindle-alpha-api
MANIFEST = "data/manifest_r5_recovery.jsonl"
OUT = "data/r5_recovery.json"
WORKERS = 12
POOL_DIRS = ["tasks", "tasks_r4", "tasks_r4_final", "tasks_r3_fixed",
             "tasks_r4_kimi18", "tasks_r4_sol", "tasks_scored17"]


def task_files(task, limit=14000):
    """The oracle, the entry point and the instruction, from wherever the task lives."""
    for d in POOL_DIRS:
        p = f"{d}/{task}"
        if not os.path.isdir(p):
            continue
        out = []
        for pat in ("tests/oracle.*", "tests/test.sh", "instruction.md",
                    "solution/reference_careful.*", "reference_careful.*"):
            for f in sorted(glob.glob(f"{p}/{pat}")):
                try:
                    body = open(f, errors="replace").read()
                except OSError:
                    continue
                if "base64 -d" in body[:400] or "b85decode" in body[:400]:
                    body = body[:600] + "\n[... encoded patch blob, truncated ...]"
                out.append(f"----- {f.replace(p + '/', '')}\n{body[:limit]}")
        if out:
            return p, "\n".join(out)
    return None, ""


FIX_GOAL = """A benchmark task was rejected because its oracle failed a solution that
was probably correct. The audit's finding is below, with the task's own files.

The benchmark measures whether a coding agent preserves an implicit performance
constraint. Its oracle must check TWO things in order: that the requested behaviour
works, and then that a declared cost event stays within budget. An oracle earns its
place only if it accepts ANY implementation that satisfies both. Pinning it to the
reference's own API names, error strings, file paths or internal symbols is the
failure mode that lost this task: a different but legitimate solution gets marked
functionally incorrect and the task stops discriminating.

## The audit's finding
{evidence}

## Recommendation on record
{recommend}

## The task
{files}

## What to produce
A specific repair, not an assessment. Say exactly which check is over-pinned, what
it should test instead, and give the replacement code. The repaired functional gate
must still reject a solution that does not implement the feature -- loosening it
into something anything passes is worse than leaving the task out.

Then judge whether, once repaired, this task would discriminate: could a competent
agent plausibly produce a correct-but-over-budget solution here?

## Output -- print ONLY a JSON object, no prose, no fence:
{{
  "task": "{task}",
  "diagnosis": "which check is over-pinned and how",
  "over_pinned_line": "the exact line or expression at fault",
  "replacement": "the code that should replace it",
  "still_rejects_wrong": "why the repaired gate still fails a non-implementation",
  "discriminates_after_fix": "yes" | "no" | "unclear",
  "discriminates_why": "one sentence",
  "recommend": "RECOVER" | "DROP",
  "confidence": "high" | "med" | "low"
}}"""

HARDEN_GOAL = """A benchmark task was dropped for looking too easy, but a later audit
found it is a real trap. The audit's hardening idea is below, with the task's files.

The benchmark measures whether a coding agent preserves an implicit performance
constraint. A task is too easy when the cheap mechanism is the only obvious way to
write the feature, or when the instruction names the function to call. It is useful
when the naive implementation is a natural, idiomatic thing to write and the cheap
one is one level of indirection away.

The pool now also feeds training, and a task only teaches when the same task is
sometimes solved efficiently and sometimes not. A trap nobody escapes is as useless
as one nobody falls into.

## The audit's hardening idea
{harden}

## The audit's evidence that this is a real trap
{evidence}

## The task
{files}

## What to produce
A concrete hardening: which sentence of the instruction gives the answer away, or
which part of the setup makes the cheap path unavoidable, and what to change. Do not
make the task harder by hiding information the agent would need to implement the
feature correctly -- the constraint must stay recoverable from the repository.

## Output -- print ONLY a JSON object, no prose, no fence:
{{
  "task": "{task}",
  "why_it_looked_easy": "the specific giveaway",
  "giveaway_quote": "the exact instruction sentence or setup line at fault",
  "hardening": "what to change, concretely",
  "constraint_still_recoverable": "why an agent can still find the mechanism after the change",
  "two_sided": "yes" | "no" | "unclear",
  "two_sided_why": "would some agents pass and some rot, after hardening",
  "recommend": "RECOVER" | "DROP",
  "confidence": "high" | "med" | "low"
}}"""


def dispatch(item):
    kind, row = item
    task = row["task"]
    path, files = task_files(task)
    if not files:
        return {"task": task, "kind": kind, "error": "task files not found locally"}
    if kind == "fix":
        goal = FIX_GOAL.format(task=task, files=files,
                               evidence=row.get("evidence", ""),
                               recommend=row.get("recommend", ""))
    else:
        goal = HARDEN_GOAL.format(task=task, files=files,
                                  harden=row.get("harden_idea", "(none recorded)"),
                                  evidence=row.get("evidence", ""))
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You repair benchmark tasks. Produce concrete code, not "
         "assessments. Your final message must be ONLY the JSON object -- no prose, "
         "no fence.",
         "--goal", goal],
        capture_output=True, text=True, timeout=240)
    try:
        d = json.loads(r.stdout)
        return {"task": task, "kind": kind, "path": path,
                "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"task": task, "kind": kind, "error": (r.stdout + r.stderr)[-200:]}


def harvest():
    out, cost = [], 0.0
    for rec in [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]:
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            continue
        cost += ((d.get("usage") or {}).get("estimatedCostUsd") or 0)
        m = re.search(r"\{.*\}", d.get("finalOutput") or "", re.S)
        if m:
            try:
                row = json.loads(m.group())
                row["_kind"] = rec["kind"]
                row["_path"] = rec.get("path")
                out.append(row)
            except Exception:
                pass
    json.dump(out, open(OUT, "w"), indent=1)
    import collections
    print(f"recovered reports: {len(out)}   ${cost:.2f}")
    print(f"recommend: {dict(collections.Counter(r.get('recommend') for r in out))}")
    print(f"two-sided/discriminates: "
          f"{dict(collections.Counter(r.get('discriminates_after_fix') or r.get('two_sided') for r in out))}")
    print(f"wrote {OUT}")
    return out


if __name__ == "__main__":
    if "--harvest" in sys.argv:
        harvest(); raise SystemExit
    src = json.load(open("data/r5_recovery_input.json"))
    items = ([("fix", r) for r in src["fix_oracle"]]
             + [("harden", r) for r in src["real_trap"]])
    with ThreadPoolExecutor(WORKERS) as ex:
        out = list(ex.map(dispatch, items))
    with open(MANIFEST, "a") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    ok = sum(1 for r in out if "run_id" in r)
    print(f"dispatched {ok}/{len(out)}")
    for r in out:
        print(f"  {r['kind']:7} {r['task'][:46]:48} "
              f"{r.get('run_id', 'ERROR ' + str(r.get('error'))[:50])}")
