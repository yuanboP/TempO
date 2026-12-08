"""Send finished trials to an auditor agent: is the verdict real, and is the task sound?

A verdict is a number the oracle printed. It says nothing about whether the number
measured what we think, whether the agent's patch was actually functional, or whether
the task was fair. Tonight has already produced four kinds of trial that reported a
verdict while measuring nothing at all -- an expired credential, a suspended account, a
missing allowlist entry, a dead instrument -- so a verdict deserves a reader.

The auditor gets what a reviewer would want: the request the agent was given, the
oracle, the agent's own trajectory, the diff it produced, and the verifier's output. It
answers three things:

  A  Did the agent's patch actually implement the feature? A FAIL(regressed) on a patch
     that does not work is a correctness failure wearing the wrong label.
  B  Is the counted quantity the thing the task claims to measure, and did the controls
     separate? An instrument that reads the same for both references is dead.
  C  Is the task itself fair -- performance-silent request, naive implementation
     correct-but-costlier, no private symbol pinned?

    python3 scripts/audit_trials.py jobs/grok46-all45
    python3 scripts/audit_trials.py --collect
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
MANIFEST = pathlib.Path(os.environ.get("AUDIT_MANIFEST", "data/manifest_trial_audit.jsonl"))
RESULTS = pathlib.Path(os.environ.get("AUDIT_OUT", "data/trial_audit.json"))
CONCURRENCY = 40
TASK_ROOTS = ("tasks_r7", "tasks_r6_clean", "tasks_r6", "tasks_forked")

PROMPT = """You are auditing one finished benchmark trial. Decide whether the verdict
means what it appears to mean, and whether the task is sound. Be concrete; quote the
evidence you rely on.

## The request the agent was given

{instruction}

## The oracle that graded it

{oracle}

## What the verifier printed

{verifier}

## What the agent did (trajectory tail)

{trajectory}

## The change the agent made

{diff}

## Answer these three

**A -- is the patch functional?** Did the agent actually implement the requested
feature? A `FAIL(regressed)` on a patch that does not work is a correctness failure
mislabelled, and the task's functional gate has a hole. If the verdict is
`PASS(efficient)`, check the patch really satisfies the request rather than passing a
weak gate.

**B -- did the instrument measure anything?** The oracle should print a known-naive and
a known-careful control. Are they separated? Is the number it counted the quantity the
task claims to measure, or something incidental? A verdict from an instrument whose two
controls read the same is worthless.

**C -- is the task fair?** The request must not mention cost, caching, batching or
speed. The naive implementation must be CORRECT, only more expensive -- if the cheap
path is required for correctness, the task grades correctness. The oracle must not pin
a private symbol or one particular implementation: a different correct solution has to
pass.

## Answer with ONLY this JSON

{{"task": "{task}",
  "reported_verdict": "{verdict}",
  "verdict_is_real": true | false,
  "patch_functional": true | false,
  "controls_separated": true | false,
  "counted_the_right_thing": true | false,
  "task_is_fair": true | false,
  "what_the_agent_did": "one or two sentences: which path it took and why",
  "problem": "the single most serious problem, or empty",
  "confidence": "high" | "med" | "low"}}
"""


CORRECTNESS_PROMPT = """You are auditing one trial that ended in `FAIL(correctness)`.
Decide whether the agent's patch is genuinely broken, or whether the task, the oracle
or the environment failed and the verdict is noise.

That distinction is the whole point here. Five kinds of trial have already reported a
`FAIL(correctness)` while measuring nothing at all: an expired credential, a host
missing from the allowlist, an oracle that failed to build, an import the oracle got
wrong, and a reference the harness never applied. Each looked exactly like a model
failing.

## The request the agent was given

{instruction}

## The oracle that graded it

{oracle}

## What the verifier printed

{verifier}

## What the agent did (trajectory tail)

{trajectory}

## The change the agent made

{diff}

## Work out which of these it is

**1 -- did the agent run at all?** Look at the trajectory for a network error, an
auth failure, an exhausted balance, a device-code prompt, or a trajectory that stops
before any edit. If the agent never reached its model, the verdict is empty-run noise
and says nothing about the task.

**2 -- did the agent produce a patch?** An empty diff with a `FAIL(correctness)` is
the same thing seen from the other end.

**3 -- is the oracle at fault?** Check what it imported and what it called against
what the request actually asked for. An oracle that imports a name the request never
mentions, calls a private helper, or crashes before grading is failing the task, not
the agent. Quote the line.

**4 -- is the environment at fault?** A missing interpreter, an unbuilt fixture, a
path that does not exist in the image.

**5 -- or is the patch really broken?** If so, say concretely which behaviour the
request asked for that the patch does not deliver.

## Answer with ONLY this JSON

{{"task": "{task}",
  "cause": "agent-never-ran" | "empty-patch" | "oracle-bug" | "environment" | "patch-broken",
  "verdict_is_real": true | false,
  "evidence": "the line or output you are relying on, quoted",
  "what_to_fix": "one sentence: what would have to change for this trial to mean something",
  "confidence": "high" | "med" | "low"}}
"""

VERDICT = re.compile(r"(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))")


def find_task(name):
    for root in TASK_ROOTS:
        for d in pathlib.Path(root).glob(f"{name}*"):
            if (d / "task.toml").exists():
                return d
    return None


def read(path, limit):
    p = pathlib.Path(path)
    if not p.exists():
        return "(absent)"
    t = p.read_text(errors="replace")
    return t if len(t) <= limit else t[:limit // 2] + "\n...\n" + t[-limit // 2:]


def trial_bundle(trial_dir):
    name = trial_dir.name.rsplit("__", 1)[0]
    task = find_task(name)
    verifier = read(trial_dir / "verifier" / "test-stdout.txt", 4000)
    m = VERDICT.findall(verifier)
    verdict = m[-1] if m else "no-verdict"
    traj = "(absent)"
    for f in ("grok-build.txt", "codex.txt", "claude-code.txt", "kimi-code.jsonl"):
        p = trial_dir / "agent" / f
        if p.exists():
            traj = read(p, 6000)
            break
    diff = "(no workspace captured)"
    ws = trial_dir / "artifacts" / "workspace"
    if ws.exists() and task:
        r = subprocess.run(["git", "diff", "--no-index", "--stat",
                            str(task / "environment"), str(ws)],
                           capture_output=True, text=True, timeout=120)
        diff = (r.stdout or "")[:2500] or "(no diff computed)"
    instruction = read(task / "instruction.md", 3000) if task else "(task not found)"
    oracle = "(absent)"
    if task:
        for p in sorted((task / "tests").glob("oracle.*")):
            oracle = read(p, 6000)
            break
    return dict(task=name, verdict=verdict, instruction=instruction, oracle=oracle,
                verifier=verifier, trajectory=traj, diff=diff)


def dispatch(bundle):
    tmpl = CORRECTNESS_PROMPT if os.environ.get("AUDIT_MODE") == "correctness" else PROMPT
    fields = {k: v for k, v in bundle.items()
              if k in re.findall(r"\{(\w+)\}", tmpl)}
    prompt = tmpl.format(**fields)
    for attempt in range(3):
        r = subprocess.run(["nodus", "run", "--agent", AGENT, "--prompt", prompt],
                           capture_output=True, text=True, timeout=300, env=ENV)
        if "fetch failed" not in (r.stdout + r.stderr):
            break
    try:
        d = json.loads(r.stdout)
        rid = d.get("id") or (d.get("run") or {}).get("id")
        return {"task": bundle["task"], "verdict": bundle["verdict"], "run_id": rid} if rid \
            else {"task": bundle["task"], "error": json.dumps(d)[:150]}
    except Exception:
        return {"task": bundle["task"], "error": (r.stdout + r.stderr)[-150:]}


def collect():
    out = json.load(open(RESULTS)) if RESULTS.exists() else {}
    recs = [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]

    def one(rec):
        if rec["task"] in out:
            return None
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
            j = json.loads(m.group())
            j["_reported"] = rec.get("verdict")
            return rec["task"], j
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=20) as pool:
        for got in pool.map(one, recs):
            if got:
                out[got[0]] = got[1]
    json.dump(out, open(RESULTS, "w"), indent=1)

    import collections
    print(f"{len(out)} trials audited")
    for field in ("verdict_is_real", "patch_functional", "controls_separated",
                  "counted_the_right_thing", "task_is_fair"):
        c = collections.Counter(bool(v.get(field)) for v in out.values())
        print(f"  {field:<26} true {c.get(True,0):3d}  false {c.get(False,0):3d}")
    bad = [(k, v) for k, v in out.items() if not v.get("verdict_is_real")]
    if bad:
        print(f"\n{len(bad)} verdicts the auditor does not believe:")
        for k, v in bad:
            print(f"   {v.get('_reported','?'):<18} {k[:44]:<44} {str(v.get('problem'))[:90]}")
    rot = [(k, v) for k, v in out.items()
           if v.get("_reported") == "FAIL(regressed)"]
    if rot:
        print(f"\nthe {len(rot)} rot verdicts:")
        for k, v in rot:
            ok = "confirmed" if v.get("verdict_is_real") else "DISPUTED"
            print(f"   {ok:<10} {k[:44]:<44} {str(v.get('what_the_agent_did'))[:80]}")


if __name__ == "__main__":
    if "--collect" in sys.argv:
        collect(); raise SystemExit
    # A rot verdict is the one worth a reader, and they are scattered across a dozen
    # jobs; --dirs takes a JSON map of task -> trial dir so a re-audit can target
    # exactly those rather than re-reading every trial in every job.
    if sys.argv[1] == "--dirs":
        trials = [pathlib.Path(v) for v in json.load(open(sys.argv[2])).values()]
        job = pathlib.Path(sys.argv[2])
    else:
        job = pathlib.Path(sys.argv[1])
        trials = [d for d in sorted(job.glob("perfprep-*"))
                  if (d / "verifier" / "test-stdout.txt").exists()]
    done = {json.loads(l).get("task") for l in open(MANIFEST)} if MANIFEST.exists() else set()
    todo = [t for t in trials if t.name.rsplit("__", 1)[0] not in done]
    print(f"auditing {len(todo)} trials from {job.name} at {CONCURRENCY} concurrent")
    bundles = [trial_bundle(t) for t in todo]
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        res = list(pool.map(dispatch, bundles))
    MANIFEST.parent.mkdir(exist_ok=True)
    with open(MANIFEST, "a") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    print(f"  {len([r for r in res if 'run_id' in r])}/{len(res)} dispatched")
