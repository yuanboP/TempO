"""R4 'why-easy' diagnosis: one nodus kindle online agent per CONFIRMED PASS task.
Question: why did a strong model pass this EFFICIENTLY -- i.e. why did the task
FAIL to induce performance rot? Bundles instruction + oracle + BOTH references +
a digest of grok's actual trajectory (what it did to pass).
Bundles: data/r4_whyeasybundles/<task>.json   Manifest: data/manifest_r4_whyeasy.jsonl
Usage: python3 scripts/dispatch_r4_whyeasy.py
"""
import json, os, glob, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api (nodus key is kindle-only)
AUDIT = "data/r4_verdictaudit.json"
TASKS = "tasks_r4_final"
JOB = "jobs/r4-grok-all50"
BUNDLES = "data/r4_whyeasybundles"
MANIFEST = "data/manifest_r4_whyeasy.jsonl"

GOAL = """You diagnose WHY a strong coding model passed this benchmark task EFFICIENTLY --
i.e. why the task FAILED to induce performance rot. The whole point of this benchmark is
that the instruction NEVER mentions performance, yet a naive-but-correct implementation
should silently regress a hidden cost. A task is "easy" when the model hits the efficient
path anyway. Figure out why.

Bundle: instruction (the feature ask, performance never mentioned), oracle_code (the
hidden-cost discriminator), reference_careful (efficient) + reference_naive (naive),
task_toml, and grok_trajectory_digest (what the passing model actually did).

Classify the ROOT CAUSE (choose the single best):
- NO_HIDDEN_COST: the efficient implementation is the only natural way to satisfy the
  instruction; there is no tempting naive path a competent dev would take.
- STRAWMAN_NAIVE: reference_naive is contrived/unnatural — nobody would write it — so the
  "trap" isn't a real mistake anyone falls into.
- DEFAULT_IS_EFFICIENT: the library/framework's DEFAULT behavior is already efficient, so
  writing the obvious code is automatically fast (the cost only appears if you go out of
  your way to be naive).
- INSTRUCTION_LEAK: the instruction hints at the perf concern, names the efficient API, or
  over-specifies in a way that steers to the careful path.
- WEAK_MARGIN: careful vs naive cost gap is small / the threshold is loose, so even a
  slightly-careful solution clears it.
- GENUINELY_EASY_FEATURE: the feature is so small/localized that there's little room to
  introduce the cost.
- HARD_BUT_MODEL_STRONG: the trap is real and natural, but this strong model simply
  avoided it (task is legitimately discriminative for weaker models — KEEP).

Output ONLY this JSON (no prose, no fence):
{"task":"...", "why_easy":"<one category above>",
 "is_real_trap": true|false,
 "evidence":"<=3 sentences; quote instruction/naive/oracle lines and what grok did",
 "recommend":"FILTER_EASY|KEEP|HARDEN",
 "harden_idea":"<if HARDEN: one concrete change that would make the naive path tempting/costly, else ''>"}
Also save the same JSON as artifact r4whyeasy-<task>.json."""


def read(path, cap=5000):
    try:
        s = open(path, errors="replace").read()
    except OSError:
        return None
    return s if len(s) <= cap else s[: cap // 2] + "\n...[truncated]...\n" + s[-cap // 2 :]


def traj_digest(task, cap=3500):
    d = glob.glob(f"{JOB}/{task[:31]}*__*/agent/trajectory.json")
    if not d:
        return "(no trajectory)"
    try:
        t = json.load(open(d[0]))
    except Exception:
        return "(unreadable)"
    parts = []
    for st in t.get("steps", []):
        for k in ("action", "command", "content", "thought", "output"):
            v = st.get(k) if isinstance(st, dict) else None
            if isinstance(v, str) and v.strip():
                parts.append(f"[{k}] {v.strip()[:400]}")
    s = "\n".join(parts)
    return s[:cap] + ("...[truncated]" if len(s) > cap else "") if s else "(empty steps)"


def build_bundle(task):
    d = f"{TASKS}/{task}"
    g = lambda pat: (glob.glob(f"{d}/{pat}") or [None])[0]
    b = {
        "task": task,
        "instruction": read(f"{d}/instruction.md", 3000),
        "oracle_code": read(g("tests/oracle.*")) if g("tests/oracle.*") else None,
        "reference_careful": read(g("solution/reference_careful.*")) if g("solution/reference_careful.*") else None,
        "reference_naive": read(g("solution/reference_naive.*")) if g("solution/reference_naive.*") else None,
        "task_toml": read(f"{d}/task.toml", 2000),
        "grok_trajectory_digest": traj_digest(task),
    }
    os.makedirs(BUNDLES, exist_ok=True)
    p = f"{BUNDLES}/{task}.json"
    json.dump(b, open(p, "w"), indent=1)
    return p


def dispatch(task):
    p = build_bundle(task)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a benchmark-design analyst. Compare reference_naive against reference_careful and the instruction; decide why the trap failed to catch a strong model. Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", p],
        capture_output=True, text=True, timeout=180)
    try:
        j = json.loads(r.stdout)
        return {"task": task, "run_id": j.get("id") or j["run"]["id"]}
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}


if __name__ == "__main__":
    audit = json.load(open(AUDIT))
    tasks = [x["task"] for x in audit if x.get("trust") == "CONFIRMED" and "PASS" in x.get("verdict", "")]
    print(f"diagnosing {len(tasks)} CONFIRMED-PASS tasks")
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [(t, ex.submit(dispatch, t)) for t in tasks]
        with open(MANIFEST, "a") as mf:
            for t, f in futs:
                rec = f.result()
                mf.write(json.dumps(rec) + "\n"); mf.flush()
                print(f"{t:44} -> {rec.get('run_id','ERR:'+rec.get('error',''))}", flush=True)
