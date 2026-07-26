"""D1 prep: deterministic scan of all clean19 trials.
Outputs:
  data/rot_roster.jsonl          - every trial of the 19 tasks: verdict, model, reasoning, scaffold
  data/taskbundles/<task>.json   - per task: instruction + careful reference + condensed
                                   regressed trajectories (commands + reasoning text), for
                                   attaching to nodus analysis runs
Prints reasoning-log coverage stats (paper needs: F2-F4 codable subset size).
"""
import json, glob, os, re, collections

TASKS = sorted({t[len("perfprep-"):].split("__")[0] for t in os.listdir("jobs/opus48-med-clean19")
                if t.startswith("perfprep-")})
MAX_TRIALS_PER_BUNDLE = 8
OBS_TRUNC, CMD_TRUNC, MSG_TRUNC = 300, 400, 2000

def verdict_of(trial_dir):
    p = os.path.join(trial_dir, "verifier", "test-stdout.txt")
    try:
        txt = open(p, errors="replace").read()
    except OSError:
        return None
    m = re.search(r"PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)", txt)
    return m.group(0) if m else "NO_VERDICT"

def config_of(trial_dir):
    try:
        a = json.load(open(os.path.join(trial_dir, "config.json"))).get("agent", {})
        return a.get("name"), a.get("model_name"), (a.get("kwargs") or {}).get("reasoning_effort")
    except Exception:
        return None, None, None

def condense(traj_path):
    d = json.load(open(traj_path))
    steps, n_msg, n_rc = [], 0, 0
    for s in d.get("steps", []):
        msg = (s.get("message") or "").strip()
        rc = (s.get("reasoning_content") or "").strip()
        cmds = [(tc.get("arguments") or {}).get("keystrokes", "")[:CMD_TRUNC]
                for tc in (s.get("tool_calls") or [])
                if (tc.get("arguments") or {}).get("keystrokes")]
        obs = (str(s.get("observation") or ""))[:OBS_TRUNC]
        if msg: n_msg += 1
        if rc: n_rc += 1
        if msg or rc or cmds:
            steps.append({"i": s.get("step_id"), "msg": msg[:MSG_TRUNC],
                          "reasoning": rc[:MSG_TRUNC], "cmds": cmds, "obs": obs})
    return steps, len(d.get("steps", [])), n_msg, n_rc

def read(p, cap=6000):
    try:
        return open(p, errors="replace").read()[:cap]
    except OSError:
        return ""

roster, bundles = [], collections.defaultdict(list)
cov = collections.Counter()          # (scaffold, has_reasoning_text) over regressed trials
for task in TASKS:
    for trial_dir in sorted(glob.glob(f"jobs/*/perfprep-{task}__*")):
        v = verdict_of(trial_dir)
        if v is None:
            continue
        scaffold, model, effort = config_of(trial_dir)
        rec = {"task": task, "trial": trial_dir, "verdict": v,
               "scaffold": scaffold, "model": model, "reasoning": effort,
               "job": trial_dir.split("/")[1]}
        traj = os.path.join(trial_dir, "agent", "trajectory.json")
        if v == "FAIL(regressed)" and os.path.exists(traj):
            try:
                steps, n, n_msg, n_rc = condense(traj)
                rec.update(n_steps=n, n_msg_steps=n_msg, n_reasoning_steps=n_rc)
                cov[(scaffold, (n_msg + n_rc) > 0)] += 1
                bundles[task].append({**rec, "steps": steps})
            except Exception as e:
                rec["traj_error"] = str(e)[:100]
        roster.append(rec)

with open("data/rot_roster.jsonl", "w") as f:
    for r in roster:
        f.write(json.dumps(r) + "\n")

os.makedirs("data/taskbundles", exist_ok=True)
for task in TASKS:
    trials = bundles[task]
    # prefer trials with reasoning text, then model diversity
    trials.sort(key=lambda t: (-(t["n_msg_steps"] + t["n_reasoning_steps"]), t["model"] or ""))
    picked, seen_models = [], collections.Counter()
    for t in trials:                       # round-robin-ish: max 2 per model
        if seen_models[t["model"]] < 2 and len(picked) < MAX_TRIALS_PER_BUNDLE:
            picked.append(t); seen_models[t["model"]] += 1
    tdir = f"tasks/perfprep-{task}"
    ref = read(f"{tdir}/reference_careful.sh") or read(f"{tdir}/solution/reference_careful.sh")
    bundle = {"task": task,
              "instruction": read(f"{tdir}/instruction.md"),
              "reference_careful": ref,
              "oracle": read(f"{tdir}/tests/oracle.py", 4000) or read(f"{tdir}/oracle.sh", 4000),
              "verdict_counts": dict(collections.Counter(
                  f"{r['model']}|{r['reasoning']}|{r['verdict']}" for r in roster if r["task"] == task)),
              "n_regressed_total": len(trials), "n_included": len(picked),
              "trials": picked}
    json.dump(bundle, open(f"data/taskbundles/{task}.json", "w"))

# ---- report
vc = collections.Counter(r["verdict"] for r in roster)
print(f"tasks: {len(TASKS)}  trials: {len(roster)}  verdicts: {dict(vc)}")
print("\nregressed-trial reasoning coverage by scaffold (has msg/reasoning text?):")
for (sc, has), n in sorted(cov.items()):
    print(f"  {sc or '?':12} text={has}: {n}")
print("\nper-task: total regressed / bundled / bundle size:")
for task in TASKS:
    sz = os.path.getsize(f"data/taskbundles/{task}.json") // 1024
    print(f"  {task:32} {len(bundles[task]):3} / {min(len(bundles[task]), MAX_TRIALS_PER_BUNDLE)}  {sz}KB")
