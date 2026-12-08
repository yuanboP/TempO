"""Hand each unbuildable task's Dockerfile back to an agent, with the real error.

Sixty-eight built tasks never reached calibration because their image failed to
build, and Modal's failure surfaces through harbor as `RemoteError: Image build
failed` with the log discarded -- so they sat in the reject pile with no cause. Now
that scripts/dockerfile_errors.py recovers the failing builder command, the fix is
mechanical enough to delegate: the agent gets the Dockerfile, the setup script, and
the command that exited non-zero, and returns a corrected Dockerfile.

The repository pin must survive. Every one of these tasks is a specific parent commit
of a specific repository, and an agent that "fixes" the build by moving to a newer
base image or a floating ref has silently changed the exam.

    python3 scripts/repair_images.py --limit 60
    python3 scripts/repair_images.py --collect
"""
import json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

# The grok workspace answers every run with "Not signed in" while its
# authStatus still reads healthy, so 400 screens, 17 repairs and 20 audits
# came back failed with nothing run. Default to the opus-5 workspace.
AGENT = os.environ.get("R6_AGENT", "0d5bc541-3425-4ee2-88de-0dc56e33f53b")
# Every nodus call needs this workspace's key explicitly: the CLI otherwise
# falls back to whatever NODUS_API_KEY is set globally, which is a different
# workspace and answers "not found" for these run ids.
# An empty GROK_NODUS_KEY means "use the CLI's own default key" -- the older
# manifests were dispatched on another workspace and their run ids are not
# visible from this one.
ENV = dict(os.environ)
if os.environ.get("GROK_NODUS_KEY") != "":
    ENV["NODUS_API_KEY"] = os.environ["GROK_NODUS_KEY"]  # no literal fallback: a public repo must not carry keys
ERRORS = pathlib.Path("data/dockerfile_errors.json")
MANIFEST = pathlib.Path("data/manifest_image_repair.jsonl")
TASKS = pathlib.Path(os.environ.get("R6_TASKS_ROOT", "tasks_r7"))
CONCURRENCY = 40

PROMPT = """Repair one Docker image that fails to build. Return a corrected Dockerfile.

Run `export GH_TOKEN={token}` first.

## The task

`{task}` pins a specific parent commit of a specific repository. That pin IS the
exam: an agent will be dropped into this checkout and asked to add a feature. Do not
change which repository or which commit is fetched, and do not swap a pinned base
image for a floating tag to make the build go through. Fix the build, keep the exam.

## The Dockerfile that fails

```dockerfile
{dockerfile}
```

## The setup script it runs

```bash
{setup}
```

## The builder command that exited non-zero

```
{failing}
```

## The tail of the build log

```
{tail}
```

## What to do

Work out why that command fails and fix the cause, not the symptom. Common ones:

  - a base image that already ships the tool the Dockerfile installs again (node
    images ship yarn, so `npm i -g yarn` dies with EEXIST)
  - a download URL for a version that no longer exists on the vendor's CDN
  - `apt-get install` of a package that is not in that distribution's repositories
  - a toolchain fetched from a network host the build has no access to
  - PEP 668: `pip install` outside a venv on a Debian/Ubuntu base

Verify your reasoning against the actual base image and the actual package index --
clone or curl to check, do not guess a version number.

If the task cannot be built at all on 2 CPU / 4 GB in 15 minutes without a database,
GPU or browser, say so instead of inventing a Dockerfile: `"repairable": "no"`.

## Answer with ONLY this JSON

{{"task": "{task}",
  "repairable": "yes" | "no",
  "cause": "one sentence on why the build failed",
  "dockerfile": "the full corrected Dockerfile, as one string",
  "changed": "what you changed, one line",
  "why_it_will_build": "the evidence you checked -- the tag that exists, the package that is present"}}
"""


def gh_token():
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def read(p, limit):
    p = pathlib.Path(p)
    return p.read_text(errors="replace")[:limit] if p.exists() else "(absent)"


def dispatch(name, rec, token):
    d = TASKS / name
    prompt = PROMPT.format(task=name, token=token,
                           dockerfile=read(d / "environment" / "Dockerfile", 6000),
                           setup=read(d / "environment" / "setup.sh", 3000),
                           failing=rec.get("failing_command") or "(not captured)",
                           tail=rec.get("tail") or "(not captured)")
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
    applied, refused, pending = [], [], 0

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
        if j.get("repairable") != "yes" or not j.get("dockerfile"):
            refused.append((name, str(j.get("cause"))[:70]))
            continue
        p = TASKS / name / "environment" / "Dockerfile"
        if not p.exists():
            continue
        p.write_text(j["dockerfile"])
        applied.append((name, str(j.get("changed"))[:70]))
    pending = len(recs) - len(got)
    print(f"{len(applied)} Dockerfiles rewritten, {len(refused)} declared unbuildable, "
          f"{pending} still running")
    for n, why in applied[:20]:
        print(f"   fixed   {n[:44]:<44} {why}")
    for n, why in refused[:10]:
        print(f"   refused {n[:44]:<44} {why}")
    json.dump([n for n, _ in applied], open("data/image_repaired.json", "w"), indent=1)


if __name__ == "__main__":
    if "--collect" in sys.argv:
        collect(); raise SystemExit
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 60
    errs = json.load(open(ERRORS))
    done = {json.loads(l).get("task") for l in open(MANIFEST)} if MANIFEST.exists() else set()
    todo = [(k, v) for k, v in errs.items()
            if not v.get("ok") and k not in done and (TASKS / k).exists()][:limit]
    print(f"repairing {len(todo)} images at {CONCURRENCY} concurrent")
    token = gh_token()
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        res = list(pool.map(lambda kv: dispatch(kv[0], kv[1], token), todo))
    MANIFEST.parent.mkdir(exist_ok=True)
    with open(MANIFEST, "a") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    print(f"  {len([r for r in res if 'run_id' in r])}/{len(res)} dispatched")
