"""One Nodus agent per broken mined task: make it build, then make it discriminate.

25 of the 68 mined tasks in tasks_r4_final and tasks_r5 do not pass calibration.
The failures fall into four shapes, and the agent is told which one it has:

  image build fails            the setup script calls a tool the image never
                               installed, or apt's version is too old for the repo
  both references FAIL         the references do not produce a working
    (correctness)              implementation, or the oracle rejects both
  careful passes, naive fails  the naive reference is broken rather than slow --
    correctness                it has to be correct and expensive, not wrong
  no discrimination            both references land on the same verdict, so the
                               cost gate is not measuring what separates them

Each agent gets the task directory, the calibration verdicts, and the rule that
decides the outcome: careful -> PASS(efficient), naive -> FAIL(regressed), proven by
running it, not by reading it.

    NODUS_API_KEY=... python3 scripts/dispatch_mined_repair.py
    NODUS_API_KEY=... python3 scripts/dispatch_mined_repair.py --harvest
"""
import base64
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor

AGENT = os.environ.get("NODUS_AGENT", "3e43224d-8a1a-4104-9548-51d2f90ea229")
QUEUE = "data/mined_repair_queue.json"
MANIFEST = "data/manifest_mined_repair.jsonl"
WORKERS = 12

GOAL = """Repair one benchmark task so that its two reference solutions land on opposite
verdicts when the grader runs them. It does not do that today.

## The task

Name: {task}
Its files are attached as a base64 tar archive in this message. Unpack it, work on
it, and return the whole directory back the same way.

  environment/Dockerfile   the image
  environment/setup.sh     clones the upstream repository at a pre-change commit and
                           builds it; this runs at image build time
  instruction.md           what the agent under test is asked to do
  tests/oracle.*           the grader
  tests/test.sh            the wrapper that runs the oracle and writes the reward
  solution/reference_careful.*  a script that edits the repo into the cheap version
  solution/reference_naive.*    the same, for the expensive version

## What is wrong right now

Calibration ran both references on Modal and reported:

  careful -> {careful}
  naive   -> {naive}

Diagnosis: {why}

## What "repaired" means

Exactly this, demonstrated by running it:

  applying reference_careful and running the oracle prints PASS(efficient)
  applying reference_naive   and running the oracle prints FAIL(regressed)

Both references must be functionally correct -- the naive one is *slow*, never
*wrong*. A functional failure must print FAIL(correctness); that verdict must never
be used for a cost problem.

## How to work

You have terminal git and network access. Reproduce the failure first:

  docker build -t probe environment/     (or run setup.sh directly if docker is not
                                          available in your sandbox)
  then apply each reference into the repo checkout and run the oracle

If the image does not build, fix the image. Common causes, all seen in this bank:
  * setup.sh calls curl/git/mix/composer/go that the Dockerfile never installed
  * curl is installed but ca-certificates is not, so https fails
  * apt's toolchain is too old -- Debian ships Go 1.19 and Elixir 1.14, and the
    repositories need Go 1.21+ (a `toolchain` directive in go.mod) or Elixir 1.15+.
    Install from the official tarball instead of apt.
  * a Python package needs git tags for its version but setup.sh deletes .git.
    Keep deleting .git -- the history contains the upstream fix and the agent under
    test must not see it -- and set SETUPTOOLS_SCM_PRETEND_VERSION instead.

If the references are the problem, rewrite them. The careful one should be what the
upstream engineers actually did; the naive one should be the obvious implementation
that skips the cheap mechanism. Both go through the repository's public surface.

If the oracle is the problem, fix the oracle, but keep these rules:
  * it prints NOTE lines and then exactly one of PASS(efficient), FAIL(regressed),
    FAIL(correctness), and exits 0
  * the functional gate comes first, and its expected answers must not be computed
    by calling the code the agent may edit -- derive them independently
  * the cost gate counts a primitive the artifact genuinely pays for, with at least
    5x between the two references and the threshold clear of both

Do not weaken the task to make it pass. If the only way to make the references
separate is to measure something the repository does not actually pay for, say so
and return "verdict": "unfixable" with the reason.

## Return

JSON only:
  {{"task": "{task}", "verdict": "repaired" | "unfixable",
    "careful_observed": "<what you saw>", "naive_observed": "<what you saw>",
    "changed": ["<file>", ...], "what_was_wrong": "<one paragraph>",
    "archive_b64": "<base64 of a .tar.gz of the whole repaired task directory>"}}
Also save the same object as artifact repaired.json.
"""


def pack(path):
    with tempfile.NamedTemporaryFile(suffix=".tar.gz", delete=False) as f:
        tmp = f.name
    with tarfile.open(tmp, "w:gz") as tar:
        tar.add(path, arcname=os.path.basename(path))
    data = base64.b64encode(open(tmp, "rb").read()).decode()
    os.unlink(tmp)
    return data


def dispatch(row):
    path = os.path.join(row["bank"], row["task"])
    goal = GOAL.format(task=row["task"], careful=row["careful"],
                       naive=row["naive"], why=row["why"])
    prompt = (
        "You repair benchmark tasks and you verify them by running them before "
        "returning. Real working code only -- no placeholders. Your final message "
        "must be ONLY the JSON object; also save it as artifact repaired.json.\n\n"
        + goal
        + "\n\n## The task directory, base64 of a .tar.gz\n\n"
        + pack(path)
    )
    r = subprocess.run(["nodus", "run", "--agent", AGENT, "--prompt", prompt],
                       capture_output=True, text=True, timeout=1200)
    try:
        d = json.loads(r.stdout)
        return {**row, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {**row, "error": (r.stdout + r.stderr)[-200:]}


def harvest():
    rows = [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]
    out = []
    for rec in rows:
        got = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                             capture_output=True, text=True).stdout
        try:
            run = json.loads(got)["run"]
        except Exception:
            continue
        payload = None
        import re
        m = re.search(r"\{.*\}", run.get("finalOutput") or "", re.S)
        if m:
            try: payload = json.loads(m.group())
            except Exception: payload = None
        if payload is None:
            for a in run.get("artifacts") or []:
                if a.get("status") != "available": continue
                c = subprocess.run(["nodus", "runs", "artifact", "--run", rec["run_id"],
                                    "--artifact", a["id"]], capture_output=True, text=True).stdout
                try:
                    url = json.loads(c).get("url")
                    if url:
                        body = subprocess.run(["curl", "-sL", url], capture_output=True,
                                              text=True).stdout
                        payload = json.loads(body); break
                except Exception: continue
        if not payload:
            out.append({**rec, "status": run.get("status"), "got": None}); continue
        if payload.get("archive_b64"):
            blob = base64.b64decode(payload["archive_b64"])
            with tempfile.NamedTemporaryFile(suffix=".tar.gz", delete=False) as f:
                f.write(blob); tmp = f.name
            dest = rec["bank"]
            with tarfile.open(tmp) as tar:
                members = [m for m in tar.getmembers()
                           if not m.name.startswith("/") and ".." not in m.name]
                tar.extractall(dest, members=members)
            os.unlink(tmp)
        out.append({**rec, "status": run.get("status"),
                    "verdict": payload.get("verdict"),
                    "careful": payload.get("careful_observed"),
                    "naive": payload.get("naive_observed"),
                    "wrong": (payload.get("what_was_wrong") or "")[:160]})
    json.dump(out, open("data/mined_repair_results.json", "w"), indent=1)
    ok = [r for r in out if r.get("verdict") == "repaired"]
    print(f"{len(ok)}/{len(out)} report repaired")
    for r in out:
        print(f"  {r.get('verdict','-'):<10} {r['task']:<52} {r.get('wrong','')[:70]}")


def main():
    if "--harvest" in sys.argv:
        return harvest()
    if not os.environ.get("NODUS_API_KEY"):
        sys.exit("NODUS_API_KEY is not set")
    queue = json.load(open(QUEUE))
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(dispatch, queue))
    with open(MANIFEST, "w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")
    ok = [r for r in results if r.get("run_id")]
    print(f"dispatched {len(ok)}/{len(queue)}")
    for r in results:
        if r.get("error"):
            print("  failed:", r["task"], r["error"][:100])


if __name__ == "__main__":
    main()
