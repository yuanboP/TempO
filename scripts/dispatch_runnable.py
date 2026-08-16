"""Runnability audit: 20 Nodus agents asking whether the shipped artifact executes.

Earlier rounds asked whether the artifact is consistent, complete and anonymous.
None asked the question a reviewer actually acts on: if I unpack this and follow
the README, does anything run?

The agents cannot execute the tasks -- that needs Docker, a model key and network
-- so each lane reads the complete build and verification chain for its tasks and
reasons about whether it would run: what the image installs, what it fetches, what
the entry point assumes, what the oracle needs, and what happens when any of that
is unavailable. A lane owns whole tasks, so it sees the Dockerfile, the setup
script, the test entry point and the oracle together rather than in fragments.

Harvest: python3 scripts/dispatch_runnable.py --harvest
"""
import json, re, subprocess, sys, zipfile

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex harness + kindle-alpha-api
ZIP = "output/aaai27-ready-to-submit/rotcodebench-code-data.zip"
MANIFEST = "data/manifest_runnable.jsonl"


def zopen():
    return zipfile.ZipFile(ZIP)


def task_bundle(task_path, limit=26000):
    """Everything needed to judge whether one task runs, in one payload."""
    out = []
    with zopen() as z:
        for n in sorted(z.namelist()):
            if f"/{task_path}/" not in n or n.endswith("/"):
                continue
            base = n.rsplit("/", 1)[-1]
            if base.endswith((".png", ".jpg", ".pdf")):
                continue
            try:
                body = z.read(n).decode("utf-8", "replace")
            except Exception:
                continue
            if len(body) > limit:
                body = body[:limit] + f"\n[... {len(body)-limit} more bytes ...]"
            out.append(f"----- {n.split('/tasks/')[1]}\n{body}")
    return "\n".join(out)


def tasks_in(group):
    with zopen() as z:
        return sorted({n.split(f"/tasks/{group}/")[1].split("/")[0]
                       for n in z.namelist() if f"/tasks/{group}/" in n
                       and len(n.split(f"/tasks/{group}/")[1].split("/")) > 1})


def zget(*want, limit=40000):
    out = []
    with zopen() as z:
        for n in sorted(z.namelist()):
            if any(w in n for w in want) and not n.endswith("/"):
                try:
                    out.append(f"----- {n}\n"
                               + z.read(n).decode("utf-8", "replace")[:limit])
                except Exception:
                    pass
    return "\n".join(out)


CONTEXT = """You are checking whether a released benchmark artifact actually runs.
A reviewer unpacks the ZIP, reads the README, and tries to execute a task. Your
job is to predict, from the shipped files, whether that works and where it breaks.

Each task is a Harbor task. The contract is:
  task.toml            declares the agent and verifier phases, timeouts, network
  environment/Dockerfile   builds the image
  environment/setup.sh     prepares the repository inside it
  instruction.md       the request the agent sees
  tests/test.sh        the verifier entry point; writes a reward file
  tests/oracle.*       the functional and cost checks
  solution/solve.sh    a reference patch, where present
  reference_careful.*  the upstream mechanism-preserving fix
  reference_naive.*    a correct but over-budget implementation, where present

The verifier phase runs with no network. The agent phase runs with an allowlist.
Cost is measured by counting an event, not by wall time, on all but two tasks.

Judge runnability concretely. Things that would actually stop a reviewer:
- an image that cannot build: a base image that no longer exists, an unpinned
  dependency that has since changed, a fetch from a host the allowlist omits
- an entry point that assumes a path, tool or environment variable that the
  shipped files never create
- an oracle that needs a service, a fixture or a file that does not ship
- a reward contract the harness would not read
- a reference that cannot be applied to the shipped snapshot

Things that are NOT defects: needing Docker, needing a model API key for the
agent phase, or downloading pinned dependencies from a public registry that the
allowlist names.

Say what would break, at which step, and whether the shipped files let a reviewer
recover."""

RULES = """
## Output -- print ONLY a JSON object, no prose, no fence:
{
  "lane": "<lane key>",
  "runnable": "yes" | "probably" | "unclear" | "no",
  "findings": [
    {"severity": "blocker" | "concern" | "nit",
     "task": "which task, or 'all'",
     "step": "build" | "setup" | "agent" | "verifier" | "oracle" | "docs",
     "what": "one sentence",
     "evidence": "the exact shipped line that shows it",
     "why": "what fails and when",
     "fix": "smallest change"}
  ],
  "checked": "which files you actually traced, step by step"
}
"blocker" means a reviewer cannot run the task at all. Empty findings with
runnable "yes" is a valid and useful answer."""


def lanes():
    scored = tasks_in("scored")
    control = tasks_in("control")
    out = {}
    # one lane per pair of scored tasks: the whole chain for both, uncut
    for i in range(0, len(scored), 2):
        chunk = scored[i:i + 2]
        key = "run-" + chunk[0].removeprefix("perfprep-")[:22]
        out[key] = ("Trace the full build-and-verify chain for these tasks and say "
                    "whether each runs.\n\n"
                    + "\n\n".join(task_bundle(f"scored/{t}") for t in chunk))
    # controls, two at a time: one lane carried four and overran the request limit
    for i in range(0, len(control), 2):
        chunk = control[i:i + 2]
        key = "run-ctrl-" + str(i // 2 + 1)
        out[key] = ("Same, for these post-cutoff control tasks.\n\n"
                    + "\n\n".join(task_bundle(f"control/{t}", limit=12000)
                                  for t in chunk))
    # cross-cutting lanes
    out["run-contract"] = (
        "Every task declares its contract in task.toml. Compare all 28 against each "
        "other: are the schema version, artifact rules, timeouts, network modes and "
        "allowlists consistent, and would any task's declaration make the harness "
        "behave differently from what the paper describes? The paper says the task "
        "container has no outbound network and that all 130 attempted upstream "
        "fetches failed; judge that against the allowlists you see.\n\n"
        + zget("task.toml", limit=6000))
    out["run-verifier-contract"] = (
        "Every verifier writes a reward file and prints a verdict string. Compare all "
        "28 entry points: do they agree on the reward path, the verdict vocabulary, "
        "the exit code convention and the timeout, and would any of them report "
        "success when the oracle did not run at all?\n\n"
        + zget("tests/test.sh", limit=5000))
    out["run-scripts"] = (
        "The README promises three commands run from the unpacked root. Read them and "
        "say whether each runs on a clean machine with only the standard library, "
        "what it reads, and what it does if a shipped file is missing or "
        "malformed.\n\n" + zget("scripts/", limit=30000)
        + "\n\nREADME:\n" + zget("README.md"))
    out["run-images"] = (
        "Every task builds its own image. Compare all 28 Dockerfiles and setup "
        "scripts: which base images are pinned to a digest and which to a floating "
        "tag, which fetch from the network at build time and from where, and which "
        "would fail today if an upstream tag moved or a package version "
        "disappeared.\n\n" + zget("environment/", limit=4500))
    return out


def dispatch(key, body):
    goal = f"{CONTEXT}\n\n# Your lane: **{key}**\n{body}\n{RULES}"
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You judge whether a shipped benchmark runs. Your final "
         "message must be ONLY the JSON object -- no prose, no fence.",
         "--goal", goal],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"lane": key, "run_id": d.get("id") or d["run"]["id"],
                "goal_chars": len(goal)}
    except Exception:
        return {"lane": key, "error": (r.stdout + r.stderr)[-300:]}


def harvest():
    out, cost = {}, 0.0
    for rec in [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]:
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            continue
        cost += (d.get("usage") or {}).get("estimatedCostUsd", 0)
        m = re.search(r"\{.*\}", d.get("finalOutput") or "", re.S)
        if m:
            try:
                out[rec["lane"]] = json.loads(m.group())
            except Exception:
                out[rec["lane"]] = {"runnable": "UNPARSED",
                                    "raw": (d.get("finalOutput") or "")[:500]}
    json.dump(out, open("data/runnable_results.json", "w"), indent=1)
    print(f"parsed {len(out)} lanes, ${cost:.2f}")
    return out


if __name__ == "__main__":
    if "--harvest" in sys.argv:
        harvest(); raise SystemExit
    L = lanes()
    only = [a for a in sys.argv[1:] if not a.startswith("--")] or list(L)
    with open(MANIFEST, "a") as mf:
        for k in only:
            rec = dispatch(k, L[k])
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{k:28} -> {rec.get('run_id', 'ERROR ' + str(rec.get('error'))[:70])}"
                  f"  ({rec.get('goal_chars', 0)//1000}k)", flush=True)
