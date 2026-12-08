"""Rebuild the cost gate on tasks whose instrument measures nothing.

An auditor reading finished trials found PASS(efficient) verdicts where the oracle's
counter could not have fired: it counted tokenize calls whose input matched a filter
the careful path never produces, or compared against a threshold no implementation
could exceed. Those tasks are not easy -- they are unfalsifiable. A blind agent scores
the same as a careful one, so they can never contribute a rot verdict, and every
evaluation spent on them is spent measuring nothing.

The functional gate stays as it is. Only the cost half is rebuilt, and the rebuilt
oracle has to prove itself the same way every other one does: run both references,
print both control values, and separate them by at least 5x.

    python3 scripts/repair_oracles.py --limit 20
    python3 scripts/repair_oracles.py --collect
"""
import glob, json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGENT = os.environ.get("R6_AGENT", "0d5bc541-3425-4ee2-88de-0dc56e33f53b")
ENV = dict(os.environ)
if os.environ.get("GROK_NODUS_KEY"):
    ENV["NODUS_API_KEY"] = os.environ["GROK_NODUS_KEY"]
AUDIT = pathlib.Path("data/trial_audit.json")
MANIFEST = pathlib.Path("data/manifest_oracle_repair.jsonl")
TASK_ROOTS = ("tasks_r7", "tasks_r6_clean", "tasks_r6", "tasks_forked")
CONCURRENCY = 30

PROMPT = """Rebuild the cost gate of one benchmark task. Its instrument measures nothing.

Run `export GH_TOKEN={token}` first.

## What an auditor found

{problem}

## The request the agent is given

{instruction}

## The oracle as it stands

```
{oracle}
```

## The careful reference

```
{careful}
```

## The naive reference

```
{naive}
```

## What to rebuild

Keep the functional gate exactly as it is. Replace the cost half so that it counts an
event the two references genuinely differ on, and check your replacement by running
both references against it.

The rules the gate must satisfy:

  - The functional gate runs FIRST. A patch that does not work emits
    `FAIL(correctness)`, never `FAIL(regressed)`.
  - Measure the cost on the workload's FIRST use. A cross-call memo measured warm
    reads the same for both implementations.
  - Instrument from OUTSIDE the repository -- wrap, monkey-patch, count syscalls,
    intercept the primitive. Do not require the agent's code to call a helper you
    invented; a different correct solution has to pass.
  - Print both controls with their values: the number the naive reference scores and
    the number the careful one scores. A gate whose two controls read the same is the
    defect you are here to fix.
  - The threshold sits between them with room on both sides. Naive must exceed it by
    at least 5x what careful scores.
  - Never pin a private symbol or one particular implementation.

Verdicts, exactly one, written to the reward file the existing test.sh expects:
`PASS(efficient)` / `FAIL(regressed)` / `FAIL(correctness)`.

## Deliver it as a gist

The oracle will not fit in your final message, and writing it under /workspace/output
does not work -- nothing outside your sandbox reads that path.

    python3 - <<'PY'
    import json, os, urllib.request
    body = json.dumps({{"description": "oraclefix", "public": False,
        "files": {{"oracle.txt": {{"content": open("oracle_new.txt").read()}}}}}}).encode()
    req = urllib.request.Request("https://api.github.com/gists", data=body,
        headers={{"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json"}})
    print(json.load(urllib.request.urlopen(req))["files"]["oracle.txt"]["raw_url"])
    PY

Verify it fetches: `curl -sL <raw_url> | head -c 200`.

## Answer with ONLY this JSON

{{"task": "{task}",
  "fixable": "yes" | "no",
  "gist_raw_url": "<the raw_url you verified>",
  "oracle_filename": "{oracle_name}",
  "what_it_counts": "the event, and where it is intercepted",
  "measured": "naive scored N, careful scored M -- the numbers you actually observed",
  "why_the_old_one_was_vacuous": "one sentence"}}
"""


def gh_token():
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def find_task(name):
    for root in TASK_ROOTS:
        for d in pathlib.Path(root).glob(f"{name}*"):
            if (d / "task.toml").exists():
                return d
    return None


def read(p, limit):
    p = pathlib.Path(p) if not isinstance(p, pathlib.Path) else p
    if not p.exists():
        return "(absent)"
    t = p.read_text(errors="replace")
    return t if len(t) <= limit else t[:limit // 2] + "\n...\n" + t[-limit // 2:]


def oracle_path(task):
    for p in sorted((task / "tests").glob("oracle.*")):
        return p
    return None


def dispatch(name, problem, token):
    task = find_task(name)
    if not task:
        return {"task": name, "error": "task dir not found"}
    orc = oracle_path(task)
    refs = {k: next(iter(sorted(task.glob(f"solution/reference_{k}.*"))), None)
            for k in ("careful", "naive")}
    prompt = PROMPT.format(
        task=name, token=token, problem=problem,
        instruction=read(task / "instruction.md", 3000),
        oracle=read(orc, 7000) if orc else "(absent)",
        oracle_name=orc.name if orc else "oracle.py",
        careful=read(refs["careful"], 4000) if refs["careful"] else "(absent)",
        naive=read(refs["naive"], 4000) if refs["naive"] else "(absent)")
    r = subprocess.run(["nodus", "run", "--agent", AGENT, "--prompt", prompt],
                       capture_output=True, text=True, timeout=300, env=ENV)
    try:
        j = json.loads(r.stdout)
        rid = j.get("id") or (j.get("run") or {}).get("id")
        return {"task": name, "run_id": rid} if rid else {"task": name, "error": json.dumps(j)[:150]}
    except Exception:
        return {"task": name, "error": (r.stdout + r.stderr)[-150:]}


def collect():
    recs = [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]
    applied, refused = [], []

    def one(rec):
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True, timeout=90, env=ENV).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            return None
        if d.get("status") != "completed":
            return None
        m = re.search(r"\{.*\}", d.get("finalOutput") or "", re.S)
        if not m:
            return None
        try:
            return rec["task"], json.loads(m.group())
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=20) as pool:
        got = [g for g in pool.map(one, recs) if g]
    for name, j in got:
        task = find_task(name)
        if not task or j.get("fixable") != "yes" or not j.get("gist_raw_url"):
            refused.append((name, str(j.get("why_the_old_one_was_vacuous"))[:60]))
            continue
        body = subprocess.run(["curl", "-sL", j["gist_raw_url"]],
                              capture_output=True, text=True, timeout=120).stdout
        if len(body) < 200:
            refused.append((name, "gist empty"))
            continue
        p = oracle_path(task) or (task / "tests" / j.get("oracle_filename", "oracle.py"))
        p.write_text(body)
        applied.append((name, str(j.get("measured"))[:70]))
    print(f"{len(applied)} oracles rebuilt, {len(refused)} refused, "
          f"{len(recs) - len(got)} still running")
    for n, why in applied:
        print(f"   fixed   {n[:44]:<44} {why}")
    json.dump([n for n, _ in applied], open("data/oracle_repaired.json", "w"), indent=1)


if __name__ == "__main__":
    if "--collect" in sys.argv:
        collect(); raise SystemExit
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 20
    aud = json.load(open(AUDIT))
    done = {json.loads(l).get("task") for l in open(MANIFEST)} if MANIFEST.exists() else set()
    todo = [(k, str(v.get("problem") or "the cost gate does not separate the references"))
            for k, v in aud.items()
            if k not in done
            and (not v.get("counted_the_right_thing") or not v.get("controls_separated"))][:limit]
    print(f"rebuilding {len(todo)} oracles at {CONCURRENCY} concurrent")
    token = gh_token()
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        res = list(pool.map(lambda kv: dispatch(kv[0], kv[1], token), todo))
    MANIFEST.parent.mkdir(exist_ok=True)
    with open(MANIFEST, "a") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    print(f"  {len([r for r in res if 'run_id' in r])}/{len(res)} dispatched")
