"""For the 5 R3 tasks whose instruction.md was touched at the oracle epoch boundary,
have nodus judge whether the change is SUBSTANTIVE (task the agent solved is now a
different task -> old solutions invalid -> must re-run the agent) or COSMETIC
(whitespace / typo / clarification that doesn't change the required behavior -> the
old agent solutions are still valid -> can re-grade with the new oracle, no LLM cost).
Bundles: data/r3_instrdiff_bundles/<task>.json  Manifest: data/manifest_r3_instrdiff.jsonl
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api
OLD = "tasks_r3_staging"    # pre-fix instruction (07-24)
NEW = "tasks_r3_fixed"      # post-fix instruction (07-25)
TASKS = ["alpine-resize", "docker-compose-prestart", "falcon-lazy-media",
         "playframework-assets-encodings", "polymer-after-first-render"]
BUNDLES = "data/r3_instrdiff_bundles"
MANIFEST = "data/manifest_r3_instrdiff.jsonl"

GOAL = """A benchmark task's instruction.md was edited when its oracle was repaired. We must
decide whether previously-collected agent SOLUTIONS (produced against the OLD instruction)
can be RE-GRADED with the new oracle, or whether the agents must RE-RUN from scratch.

That hinges on ONE question: does the instruction change the TASK the agent must solve —
the required observable behavior/feature — or is it merely cosmetic (wording, formatting,
clarification, typo, added example that doesn't add a requirement)?

Bundle: old_instruction (what past agents saw), new_instruction (current).

Rules:
- SUBSTANTIVE if the new version adds/removes/changes a REQUIREMENT, API/flag/behavior the
  agent must implement, or otherwise makes a solution correct-for-old but wrong-for-new (or
  vice-versa). Then old solutions are invalid -> RE_RUN.
- COSMETIC if any solution correct under old is still correct under new and vice-versa
  (pure rewording, formatting, clarifying existing intent, fixing a typo). Then RE_GRADE ok.

Output ONLY this JSON (no prose, no fence):
{"task":"...", "change":"SUBSTANTIVE|COSMETIC|UNCERTAIN",
 "decision":"RE_RUN|RE_GRADE",
 "evidence":"<=3 sentences quoting the specific added/removed requirement, or noting only wording changed"}
Also save the same JSON as artifact r3instrdiff-<task>.json."""


def read(p):
    try:
        return open(p, errors="replace").read()[:6000]
    except OSError:
        return "(missing)"


def dispatch(task):
    b = {"task": task,
         "old_instruction": read(f"{OLD}/perfprep-{task}/instruction.md"),
         "new_instruction": read(f"{NEW}/perfprep-{task}/instruction.md")}
    os.makedirs(BUNDLES, exist_ok=True)
    p = f"{BUNDLES}/{task}.json"
    json.dump(b, open(p, "w"), indent=1)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "Diff the two instructions carefully. A change is SUBSTANTIVE only if it alters what the agent must implement. Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", p],
        capture_output=True, text=True, timeout=180)
    try:
        j = json.loads(r.stdout)
        return {"task": task, "run_id": j.get("id") or j["run"]["id"]}
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(dispatch, t) for t in TASKS]
        with open(MANIFEST, "a") as mf:
            for f in futs:
                rec = f.result()
                mf.write(json.dumps(rec) + "\n"); mf.flush()
                print(f"{rec['task']:34} -> {rec.get('run_id','ERR:'+rec.get('error',''))}", flush=True)
