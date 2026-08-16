"""First-wave verification of DeepSeek-V4-Pro (run under claude-code via cliproxy).
Question: is each verdict GENUINE, or an artifact of the claude-code+cliproxy harness
(agent produced no/malformed edits), or oracle over-pinning? Bundles the trajectory
digest (did it actually edit? how much?) + verifier stdout + oracle + instruction.
Bundles: data/deepseek_audit_bundles/<task>.json  Manifest: data/manifest_deepseek_audit.jsonl
Usage: python3 scripts/dispatch_deepseek_audit.py
"""
import json, os, glob, re, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api
JOB = "jobs/r4-deepseek-cc-11"
TASKS = "tasks_r4_final"
BUNDLES = "data/deepseek_audit_bundles"
MANIFEST = "data/manifest_deepseek_audit.jsonl"
VERD = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")

GOAL = """You verify one DeepSeek-V4-Pro trial. DeepSeek ran under the claude-code harness
through an OpenAI->Anthropic translation proxy (cliproxy). We need to know whether each
verdict is TRUSTWORTHY or an ARTIFACT of that harness path.

Bundle: verdict, verifier_stdout (why the oracle graded it, incl. note=), trajectory_digest
(n_steps + tool-use counts + files the agent edited), instruction (feature ask), oracle_code.

Decide the cause:
- GENUINE: the agent DID engage (real edits, many steps) and the verdict reflects the
  actual quality of its solution. A FAIL(correctness) here means DeepSeek genuinely got the
  feature wrong; FAIL(regressed) means it was correct-but-slow; PASS is a real efficient solve.
- HARNESS_ARTIFACT: the agent produced NO or trivial edits (near-zero tool use / empty
  trajectory / it echoed the tools were unavailable / malformed tool calls), so the
  FAIL(correctness) is caused by the claude-code+cliproxy path failing to deliver the
  agent's work, NOT by DeepSeek's ability.
- ORACLE_OVERPIN: the agent's edits look correct for the feature but the oracle rejects
  them for pinning an implementation detail the instruction never requires.

Output ONLY this JSON (no prose, no fence):
{"task":"...", "verdict":"<recorded>",
 "cause":"GENUINE|HARNESS_ARTIFACT|ORACLE_OVERPIN|UNCERTAIN",
 "engaged": true|false,
 "evidence":"<=3 sentences: cite n_steps/edits and the verifier note=",
 "recommend":"KEEP|RERUN_NATIVE|FIX_ORACLE"}
Also save the same JSON as artifact deepseekaudit-<task>.json."""


def read(p, cap=6000):
    try:
        s = open(p, errors="replace").read()
    except OSError:
        return None
    return s if len(s) <= cap else s[: cap // 2] + "\n...[trunc]...\n" + s[-cap // 2 :]


def traj_digest(td):
    f = glob.glob(f"{td}/agent/trajectory.json")
    if not f:
        return "(no trajectory)"
    try:
        t = json.load(open(f[0]))
    except Exception:
        return "(unreadable)"
    steps = t.get("steps", t if isinstance(t, list) else [])
    s = json.dumps(t)
    tools = {k: s.count(k) for k in ("Edit", "Write", "str_replace", "MultiEdit", "Bash") if s.count(k)}
    # files edited (heuristic: file_path values)
    files = sorted(set(re.findall(r'"file_path"\s*:\s*"([^"]+)"', s)))[:8]
    return f"n_steps={len(steps) if hasattr(steps,'__len__') else '?'} tool_uses={tools} files_edited={files}"


def collect():
    out = {}
    for td in glob.glob(f"{JOB}/perfprep-*__*"):
        s = read(f"{td}/verifier/test-stdout.txt", 5000)
        if not s:
            continue
        v = next((x for x in VERD if x in s), None)
        if not v:
            continue
        task = os.path.basename(td).split("__")[0]
        out[task] = (v, s, td)
    return out


def bundle(task, v, stdout, td):
    full = (glob.glob(f"{TASKS}/{task}*") or [None])[0]
    d = full or f"{TASKS}/{task}"
    g = lambda pat: (glob.glob(f"{d}/{pat}") or [None])[0]
    b = {"task": task, "verdict": v, "verifier_stdout": stdout,
         "trajectory_digest": traj_digest(td),
         "instruction": read(f"{d}/instruction.md", 2500),
         "oracle_code": read(g("tests/oracle.*")) if g("tests/oracle.*") else None}
    os.makedirs(BUNDLES, exist_ok=True)
    p = f"{BUNDLES}/{task}.json"
    json.dump(b, open(p, "w"), indent=1)
    return p


def dispatch(task, v, stdout, td):
    p = bundle(task, v, stdout, td)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "Rigorous eval auditor. Use trajectory_digest to see if the agent truly engaged; cite the verifier note=. Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", p],
        capture_output=True, text=True, timeout=180)
    try:
        j = json.loads(r.stdout)
        return {"task": task, "verdict": v, "run_id": j.get("id") or j["run"]["id"]}
    except Exception:
        return {"task": task, "verdict": v, "error": (r.stdout + r.stderr)[-200:]}


if __name__ == "__main__":
    graded = collect()
    print(f"first-wave audit of {len(graded)} DeepSeek trials")
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(dispatch, t, v, s, td) for t, (v, s, td) in sorted(graded.items())]
        with open(MANIFEST, "a") as mf:
            for f in futs:
                rec = f.result()
                mf.write(json.dumps(rec) + "\n"); mf.flush()
                print(f"{rec['task']:40} {rec['verdict']:18} -> {rec.get('run_id','ERR:'+rec.get('error',''))}", flush=True)
