"""One Nodus agent per task that calibrates but dies during evaluation.

Calibration and evaluation run the same image but not the same way. Calibration
drops in a solve.sh and runs the verifier. Evaluation first installs the coding
agent's own dependencies into the container -- curl, bash, nodejs, npm, ripgrep --
and then runs the agent, and only then the verifier. Eleven tasks pass the first and
die in the second, which is a defect in the image's fitness for the agent stage, not
in the task's discrimination.

Two failure signatures, both taken from the job log rather than guessed:

  Command failed (exit 100): ... apt-get install ... nodejs npm ripgrep
      the harness bootstrap cannot install what it needs. On the Elixir images this
      is a package conflict; on others the apt lists are stale or the base has no
      matching versions.

  No reward file found at .../verifier/reward.txt
      the verifier did not write /logs/verifier/reward.txt. Either it crashed before
      writing, or the task's test.sh writes the reward somewhere else. Two mined
      tasks did exactly that in an earlier round and were silently scored zero.

    NODUS_API_KEY=... python3 scripts/dispatch_eval_stage_fix.py
    NODUS_API_KEY=... python3 scripts/dispatch_eval_stage_fix.py --harvest
"""
import base64
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor

AGENT = os.environ.get("NODUS_AGENT", "3e43224d-8a1a-4104-9548-51d2f90ea229")
FAILURES = "data/mined_eval_failures.json"
READY = "tasks_mined_ready"
MANIFEST = "data/manifest_eval_stage_fix.jsonl"
WORKERS = 8

GOAL = """Make one benchmark task survive the evaluation stage. It already passes
calibration, so its oracle and both its reference solutions are fine. What fails is
the container's fitness for the coding agent that runs inside it.

## The task

Name: {task}
Attached to this message as a .tar.gz. Unpack it, repair it, and save the repaired
directory back as an artifact (see Return).

## What actually happened

The harness reported, verbatim:

    {error}

## How the two stages differ

  calibration   copies in a solve.sh, runs it, runs tests/test.sh, reads
                /logs/verifier/reward.txt. This works today.
  evaluation    first bootstraps the coding agent inside the container --
                    if musl:  apk add --no-cache curl bash nodejs npm ripgrep
                    else:     apt-get update && apt-get install -y curl ripgrep
                then runs the agent against instruction.md, THEN runs tests/test.sh.

So the failure is in the bootstrap or in the reward path, not in the task's logic.

## What to fix, by signature

If the error is `Command failed (exit 100)` on that install line:
  The image cannot install the agent's dependencies. Reproduce it -- build the image
  and run that exact command. Common causes: a package conflict with something the
  image already provides (an Elixir or PHP image that ships its own nodejs), apt
  lists removed by the Dockerfile's cleanup so `apt-get install` has nothing to read,
  or a base too old for the requested packages.
  Fix by pre-installing what the bootstrap wants, at image build time, so the
  bootstrap finds it already present and does nothing. Do NOT remove the cleanup that
  keeps the image small unless that is the actual cause.

If the error is `No reward file found`:
  tests/test.sh must write the reward to exactly /logs/verifier/reward.txt, create
  that directory first, and exit 0 on every path -- including when the oracle
  crashes or times out. The canonical shape:

      mkdir -p /logs/verifier
      printf '0.0\\n' > /logs/verifier/reward.txt
      out=$(timeout 480 <run the oracle> 2>&1); code=$?
      printf '%s\\n' "$out"
      if printf '%s' "$out" | grep -qx 'PASS(efficient)'; then
          printf '1.0\\n' > /logs/verifier/reward.txt
      fi
      exit 0

  Check also that the oracle can run at all after an agent has edited the repository
  -- for instance that it does not depend on a file the agent is expected to replace.

## Do not change what the task measures

The oracle's thresholds, its counted primitive, instruction.md, and both references
stay as they are. You are fixing the container and the reward path. If you believe
the only fix requires changing what is measured, stop and return
"verdict": "needs-redesign" with the reason.

## Prove it

Build the image. Run the bootstrap command above inside it and confirm it succeeds.
Apply solution/reference_careful and run tests/test.sh, and confirm that
/logs/verifier/reward.txt exists and holds 1.0 with PASS(efficient) on stdout. Then
apply reference_naive and confirm FAIL(regressed) with reward 0.0.


## THE DELIVERABLE IS AN ARTIFACT, NOT A MESSAGE

Three rounds of agents before you reported success and delivered nothing, because
they put their work in the final message. The final message is truncated far below
the size of a task directory. Anything you do not save as an artifact is lost.

Before you finish:
  1. save the artifact
  2. list your artifacts and confirm it is there
  3. only then write the JSON

A run with a perfect report and no artifact has produced nothing and wasted its
budget.

## Return

JSON only:
  {{"task": "{task}", "verdict": "fixed" | "needs-redesign",
    "bootstrap_ok": true/false, "reward_path_ok": true/false,
    "careful_observed": "<verdict and reward>", "naive_observed": "<verdict and reward>",
    "root_cause": "<one paragraph>", "changed": ["<file>", ...],
    "artifact": "fixed.tar.gz"}}

Save TWO artifacts: `fixed.json` holding that object, and `fixed.tar.gz` holding
the repaired task directory. Do not put the archive in the JSON -- a base64 blob
that size does not survive the transport.
"""


def pack(path):
    """Write the task as a tarball. Base64 in the prompt does not survive the trip --
    agents reported a single flipped character mid-stream and five of seven returns
    could not be decompressed -- so the file goes over --attach instead."""
    tmp = os.path.join(tempfile.mkdtemp(), os.path.basename(path) + ".tar.gz")
    with tarfile.open(tmp, "w:gz") as tar:
        tar.add(path, arcname=os.path.basename(path))
    return tmp


def resolve(prefix):
    """Trial names are truncated; map back to the directory."""
    for d in sorted(os.listdir(READY)):
        if d.startswith(prefix):
            return d
    return None


def dispatch(item):
    prefix, error = item
    task = resolve(prefix)
    if not task:
        return {"task": prefix, "error": "no directory in " + READY}
    prompt = (
        "You repair benchmark task environments and you verify them by running "
        "them. Real working code only. Your final message must be ONLY the JSON "
        "object; also save it as artifact fixed.json.\n\n"
        + GOAL.format(task=task, error=error)
    )
    archive = pack(os.path.join(READY, task))
    r = subprocess.run(["nodus", "run", "--agent", AGENT, "--prompt", prompt,
                        "--attach", archive],
                       capture_output=True, text=True, timeout=5400)
    try:
        d = json.loads(r.stdout)
        return {"task": task, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}


def pull_archive(run_id, run, dest):
    """Download the repaired directory from the run's artifacts."""
    for a in run.get("artifacts") or []:
        if a.get("status") != "available" or not str(a.get("name","")).endswith(".tar.gz"):
            continue
        c = subprocess.run(["nodus", "runs", "artifact", "--run", run_id,
                            "--artifact", a["id"]], capture_output=True, text=True).stdout
        try:
            url = json.loads(c).get("url")
        except Exception:
            continue
        if not url:
            continue
        tmp = os.path.join(tempfile.mkdtemp(), "in.tar.gz")
        subprocess.run(["curl", "-sL", "-o", tmp, url], capture_output=True)
        try:
            with tarfile.open(tmp) as tar:
                members = [m for m in tar.getmembers()
                           if not m.name.startswith("/") and ".." not in m.name]
                tar.extractall(dest, members=members)
            return True
        except Exception as exc:
            return f"archive unusable: {type(exc).__name__}"
    return "no archive artifact"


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
                        payload = json.loads(subprocess.run(["curl", "-sL", url],
                                             capture_output=True, text=True).stdout)
                        break
                except Exception: continue
        if not payload:
            out.append({**rec, "status": run.get("status"), "verdict": None}); continue
        unpacked = pull_archive(rec["run_id"], run, READY)
        out.append({**rec, "status": run.get("status"), "unpacked": unpacked,
                    "verdict": payload.get("verdict"),
                    "bootstrap_ok": payload.get("bootstrap_ok"),
                    "reward_path_ok": payload.get("reward_path_ok"),
                    "root_cause": (payload.get("root_cause") or "")[:200]})
    json.dump(out, open("data/eval_stage_fix_results.json", "w"), indent=1)
    ok = [r for r in out if r.get("verdict") == "fixed"]
    print(f"{len(ok)}/{len(out)} report fixed\n")
    for r in out:
        print(f"  {str(r.get('verdict')):<16} {r['task']:<48} {r.get('root_cause','')[:80]}")


def main():
    if "--harvest" in sys.argv:
        return harvest()
    if not os.environ.get("NODUS_API_KEY"):
        sys.exit("NODUS_API_KEY is not set")
    failures = json.load(open(FAILURES))
    items = sorted(failures.items())
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(dispatch, items))
    with open(MANIFEST, "w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")
    print(f"dispatched {sum(1 for r in results if r.get('run_id'))}/{len(items)}")
    for r in results:
        if r.get("error"):
            print("  failed:", r["task"], r["error"][:110])


if __name__ == "__main__":
    main()
