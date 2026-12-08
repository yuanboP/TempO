"""Repair tasks that fail before they can grade anything.

Ten `FAIL(correctness)` trials were audited and only one was a broken patch. Three had
an oracle that did not compile -- `undefined: md.RendererOpt`, a missing Java package,
a C++ translation unit that would not build -- and three had an environment missing the
file the oracle needs: no `pubspec.yaml`, no `mod.ts`, no dart package config. In every
one of those six the agent's work was never graded, and the verdict was recorded
against the model.

The oracle and the image are both in scope here, because which one is at fault is
exactly what the failure does not tell you: an oracle importing a name the package
never exported and an image that never installed the package look identical from the
verifier's output.

    python3 scripts/repair_broken_tasks.py --limit 20
    python3 scripts/repair_broken_tasks.py --collect
"""
import glob, json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGENT = os.environ.get("R6_AGENT", "0d5bc541-3425-4ee2-88de-0dc56e33f53b")
ENV = dict(os.environ)
if os.environ.get("GROK_NODUS_KEY"):
    ENV["NODUS_API_KEY"] = os.environ["GROK_NODUS_KEY"]
AUDIT = pathlib.Path(os.environ.get("BROKEN_IN", "data/correctness_audit.json"))
MANIFEST = pathlib.Path(os.environ.get("BROKEN_MANIFEST", "data/manifest_broken_repair.jsonl"))
TRIALS = pathlib.Path(os.environ.get("BROKEN_TRIALS", "data/correctness_trial_dirs.json"))
TASK_ROOTS = ("tasks_r7", "tasks_forked", "tasks_r6_clean", "tasks_r6")
CONCURRENCY = 20

PROMPT = """Repair one benchmark task that fails before it grades anything.

Run `export GH_TOKEN={token}` first.

## What an auditor found

cause: {cause}
evidence: {evidence}
what would have to change: {what_to_fix}

## The task

`{task}` pins a specific parent commit of a specific repository. That pin IS the exam.
Do not change which repository or which commit is fetched, do not relax the feature
being asked for, and do not weaken the cost gate to make something pass.

## The request the agent is given

{instruction}

## The oracle

```
{oracle}
```

## The Dockerfile

```dockerfile
{dockerfile}
```

## The setup script

```bash
{setup}
```

## What the verifier printed on the failing trial

```
{verifier}
```

## What to do

Find which layer is actually broken and fix that layer.

  - **The oracle does not build or import.** It names a symbol the package does not
    export, imports a module the image does not install, or its own translation unit
    does not compile. Fix it against what the repository at this commit actually
    provides -- clone it and check, do not guess the API.
  - **The image is missing what the oracle needs.** A Dart task with no
    `pubspec.yaml` resolved, a Deno task with no `mod.ts`, a Java task with the
    package absent. Add the missing step to the Dockerfile or setup.sh.
  - **Both.** Say so and return both files.

Whatever you change, the contract stays: the functional gate runs first, a broken
patch emits `FAIL(correctness)`, the cost gate is measured on first use and separates
the two references by at least 5x, and the oracle instruments from outside the
repository.

Prove it: build the image, apply `solution/reference_careful.*`, run the oracle, then
apply `solution/reference_naive.*` and run it again. The first must print
`PASS(efficient)` and the second `FAIL(regressed)`. Report both numbers.

If the task cannot be made to work on 2 CPU / 4 GB in 15 minutes, say so with
`"repairable": "no"` rather than inventing something.

## Deliver the files as a gist

    python3 - <<'PY'
    import json, os, urllib.request
    files = {{}}
    for name in ("oracle.txt", "Dockerfile.txt", "setup.txt"):   # only the ones you changed
        if os.path.exists(name):
            files[name] = {{"content": open(name).read()}}
    body = json.dumps({{"description": "taskfix", "public": False, "files": files}}).encode()
    req = urllib.request.Request("https://api.github.com/gists", data=body,
        headers={{"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json"}})
    d = json.load(urllib.request.urlopen(req))
    print(json.dumps({{k: v["raw_url"] for k, v in d["files"].items()}}))
    PY

Check each URL fetches before you answer.

## Answer with ONLY this JSON

{{"task": "{task}",
  "repairable": "yes" | "no",
  "layer": "oracle" | "environment" | "both",
  "urls": {{"oracle.txt": "<raw_url or omit>", "Dockerfile.txt": "<raw_url or omit>", "setup.txt": "<raw_url or omit>"}},
  "cause": "one sentence on what was actually broken",
  "measured": "careful printed X, naive printed Y -- the values you observed",
  "note": "one line"}}
"""

DEST = {"oracle.txt": None, "Dockerfile.txt": "environment/Dockerfile",
        "setup.txt": "environment/setup.sh"}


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
    p = pathlib.Path(p)
    if not p.exists():
        return "(absent)"
    t = p.read_text(errors="replace")
    return t if len(t) <= limit else t[:limit // 2] + "\n...\n" + t[-limit // 2:]


def oracle_path(task):
    return next(iter(sorted((task / "tests").glob("oracle.*"))), None)


def dispatch(name, rec, token):
    task = find_task(name)
    if not task:
        return {"task": name, "error": "task dir not found"}
    trial = json.load(open(TRIALS)).get(name, "")
    prompt = PROMPT.format(
        task=name, token=token, cause=rec.get("cause", ""),
        evidence=str(rec.get("evidence"))[:1200],
        what_to_fix=str(rec.get("what_to_fix"))[:400],
        instruction=read(task / "instruction.md", 2500),
        oracle=read(oracle_path(task) or task / "tests", 7000),
        dockerfile=read(task / "environment" / "Dockerfile", 3000),
        setup=read(task / "environment" / "setup.sh", 2500),
        verifier=read(pathlib.Path(trial) / "verifier" / "test-stdout.txt", 3000)
        if trial else "(absent)")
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
        urls = j.get("urls") or {}
        if not task or j.get("repairable") != "yes" or not urls:
            refused.append((name, str(j.get("note"))[:60]))
            continue
        wrote = []
        for key, url in urls.items():
            if not url or key not in DEST:
                continue
            body = subprocess.run(["curl", "-sL", url], capture_output=True,
                                  text=True, timeout=120).stdout
            if len(body) < 100:
                continue
            rel = DEST[key]
            p = (oracle_path(task) or task / "tests" / "oracle.py") if rel is None \
                else task / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body)
            wrote.append(p.name)
        if wrote:
            applied.append((name, f"{j.get('layer')}: {', '.join(wrote)} -- {str(j.get('measured'))[:44]}"))
        else:
            refused.append((name, "gists empty"))
    print(f"{len(applied)} tasks repaired, {len(refused)} refused, "
          f"{len(recs) - len(got)} still running")
    for n, why in applied:
        print(f"   fixed   {n[:40]:<40} {why}")
    for n, why in refused:
        print(f"   refused {n[:40]:<40} {why}")
    json.dump([n for n, _ in applied], open("data/broken_repaired.json", "w"), indent=1)


if __name__ == "__main__":
    if "--collect" in sys.argv:
        collect(); raise SystemExit
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 20
    aud = json.load(open(AUDIT))
    done = {json.loads(l).get("task") for l in open(MANIFEST)} if MANIFEST.exists() else set()
    todo = [(k, v) for k, v in aud.items()
            if k not in done and v.get("cause") in ("oracle-bug", "environment")][:limit]
    print(f"repairing {len(todo)} broken tasks at {CONCURRENCY} concurrent")
    token = gh_token()
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        res = list(pool.map(lambda kv: dispatch(kv[0], kv[1], token), todo))
    MANIFEST.parent.mkdir(exist_ok=True)
    with open(MANIFEST, "a") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    print(f"  {len([r for r in res if 'run_id' in r])}/{len(res)} dispatched")
