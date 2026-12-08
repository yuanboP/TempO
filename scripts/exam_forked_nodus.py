"""Sit Claude opus-5 for the forked bank through Nodus, and grade with the same oracle.

Harbor's claude-code agent cannot authenticate in this workspace -- it injects neither
CLAUDE_CODE_OAUTH_TOKEN nor ANTHROPIC_API_KEY, so every trial came back with zero
output tokens and an `authentication_failed`. The Nodus Claude agent runs opus-5 fine;
it has been building tasks all night. The forked tasks are self-contained Python and
JavaScript, so the exam can run there and the grading can stay here, on the very oracle
Harbor would have run.

What is kept identical to a Harbor trial: the agent sees instruction.md and the
repository, never the references, the oracle or the word "cost"; the verdict comes from
tests/oracle.* unchanged; the cost gate is measured before the functional gate because
the oracle says so.

What differs, and is worth saying plainly: no container, and the agent edits by
returning file contents rather than running commands. Re-run under Harbor once its
Claude auth works, to check the two agree.

    python3 scripts/exam_forked_nodus.py --limit 6
    python3 scripts/exam_forked_nodus.py --collect
"""
import json, os, pathlib, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGENT = os.environ.get("R6_AGENT", "58b7780e-7510-4f61-966c-982246d17058")
TASKS = pathlib.Path(os.environ.get("EXAM_TASKS", "tasks_forked"))
MANIFEST = pathlib.Path(os.environ.get("EXAM_MANIFEST", "data/manifest_forked_opus5.jsonl"))
RESULTS = pathlib.Path(os.environ.get("EXAM_RESULTS", "data/forked_opus5_verdicts.json"))
CONCURRENCY = 200

PROMPT = """You are working in a repository. Implement the request below.

## The repository

{files}

## The request

{instruction}

## How to answer

Return ONLY a JSON object mapping every file you changed or added to its complete new
contents. No prose, no fence, no explanation:

{{"path/to/file.py": "<the whole file, after your change>"}}

Include the entire file, not a diff. Change as few files as the request needs. The
existing test suite must still pass.
"""


def repo_files(task_dir):
    root = task_dir / "environment" / "repo"
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and "__pycache__" not in str(p):
            out[str(p.relative_to(root))] = p.read_text(errors="replace")
    return out


def dispatch(task_dir):
    files = repo_files(task_dir)
    rendered = "\n\n".join(f"### {name}\n```\n{body}\n```" for name, body in files.items())
    prompt = PROMPT.format(files=rendered,
                           instruction=(task_dir / "instruction.md").read_text())
    r = subprocess.run(["nodus", "run", "--agent", AGENT, "--prompt", prompt],
                       capture_output=True, text=True, timeout=300)
    try:
        d = json.loads(r.stdout)
        run_id = d.get("id") or (d.get("run") or {}).get("id")
        if not run_id:
            return {"task": task_dir.name, "error": json.dumps(d)[:200]}
        return {"task": task_dir.name, "run_id": run_id}
    except Exception:
        return {"task": task_dir.name, "error": (r.stdout + r.stderr)[-200:]}


def grade(task_dir, changed):
    """Apply the agent's files to a copy of the repo and run the task's own oracle."""
    lang = "TypeScript" if (task_dir / "environment" / "repo" / "package.json").exists() else "Python"
    ext, runner = ("mjs", "node") if lang == "TypeScript" else ("py", "python3")
    work = pathlib.Path(f"/tmp/opus5exam/{task_dir.name}")
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(task_dir / "environment" / "repo", work)
    for rel, body in changed.items():
        p = work / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
    oracle = (task_dir / "tests" / f"oracle.{ext}").resolve()
    if not oracle.exists():
        return "NO-ORACLE", ""
    env = dict(os.environ, PYTHONPATH=str(work))
    r = subprocess.run([runner, str(oracle)], cwd=work, env=env,
                       capture_output=True, text=True, timeout=300)
    text = r.stdout + r.stderr
    v = [l.strip() for l in text.splitlines()
         if l.strip() in ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")]
    return (v[-1] if len(v) == 1 else f"BAD({len(v)})"), text[-400:]


def collect():
    recs = [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]
    out = json.load(open(RESULTS)) if RESULTS.exists() else {}
    for rec in recs:
        if rec["task"] in out:
            continue
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True, timeout=90).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            continue
        if d.get("status") == "running":
            continue
        cost = (d.get("usage") or {}).get("estimatedCostUsd") or 0
        text = d.get("finalOutput") or ""
        if d.get("status") != "completed" or not text.strip():
            # The empty-run trap: a verdict from an agent that never answered is noise.
            out[rec["task"]] = {"verdict": "EMPTY", "why": str(d.get("error"))[:90],
                                "cost": cost}
            continue
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            out[rec["task"]] = {"verdict": "EMPTY", "why": "no JSON in answer", "cost": cost}
            continue
        try:
            changed = json.loads(m.group())
        except Exception:
            out[rec["task"]] = {"verdict": "EMPTY", "why": "unparseable answer", "cost": cost}
            continue
        verdict, tail = grade(TASKS / rec["task"], changed)
        out[rec["task"]] = {"verdict": verdict, "files": list(changed), "cost": cost,
                            "tail": tail[-200:]}
    json.dump(out, open(RESULTS, "w"), indent=1)
    import collections
    c = collections.Counter(v["verdict"] for v in out.values())
    print(f"{len(out)} graded: {dict(c)}")
    rot = [k for k, v in out.items() if v["verdict"] == "FAIL(regressed)"]
    print(f"opus-5 rots on {len(rot)}:")
    for k in sorted(rot):
        print("   ", k)
    empty = [k for k, v in out.items() if v["verdict"] == "EMPTY"]
    if empty:
        print(f"empty runs to redo ({len(empty)}): {empty[:6]}")


if __name__ == "__main__":
    if "--collect" in sys.argv:
        collect(); raise SystemExit
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 5
    done = set()
    if MANIFEST.exists():
        done = {json.loads(l)["task"] for l in open(MANIFEST)}
    queue = [p for p in sorted(TASKS.glob("perfprep-*")) if p.name not in done][:limit]
    print(f"sitting {len(queue)} tasks on opus-5 at {CONCURRENCY} concurrent")
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        res = list(pool.map(dispatch, queue))
    MANIFEST.parent.mkdir(exist_ok=True)
    with open(MANIFEST, "a") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    for r in res:
        print(f"   {r['task']}: {r.get('run_id') or r.get('error','')[:60]}")
