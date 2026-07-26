"""R3 batch: one nodus agent per task — apply E1-E6 fixes per its validation record,
re-run dual references to prove discrimination survives, emit fixed files as artifacts.
Usage: NODUS_API_KEY=... python3 scripts/dispatch_r3_fix.py
Appends data/manifest_r3_fix.jsonl.
"""
import json, os, subprocess, glob

AGENT="4c61677a-ddc6-4c44-821b-ae9bf737dde8"
MANIFEST="data/manifest_r3_fix.jsonl"
VAL={x["task"]: x for x in json.load(open("data/r3_validation.json"))}

GOAL="""You are REPAIRING one auto-built benchmark task package (files attached). A prior validation
run produced this diagnosis — treat it as your work order:

{diagnosis}

## Repair rules (apply every one that its diseases flag; leave graded semantics intact otherwise)
- E1: exception/assert/timeout paths must NEVER emit FAIL(regressed). Candidate code failures ->
  FAIL(correctness); the oracle's own failures -> FAIL(verifier-error). regressed is ONLY for
  functionally-correct-but-over-budget.
- E4: every exit path prints exactly one verdict line. Wrap main in a catch-all that emits
  FAIL(verifier-error) with the error text. Sub-step timeouts too.
- E6: if the metric uses counters/monkeypatches/spies, add a POSITIVE self-calibration probe before
  grading: run a tiny known-naive pattern that MUST register nonzero/expected counts; if the
  instrument reads zero, emit FAIL(verifier-error) — never silently pass.
- E2: follow the disease note. Preferred fix order: (a) state the required public contract verbatim
  in instruction.md so the pin becomes a stated requirement; (b) re-express the measurement through
  public/black-box observables; never grade private symbol names the instruction doesn't pin.
- E3: widen the careful-vs-naive margin to >=5x from the threshold: amplify the workload, replace
  wall-clock with deterministic counters where the note says so, and add headroom to the threshold.
- E5: remove dependencies on absent services/network in functional tests (skip/replace those cases).

## Then PROVE the repair
1. Run setup.sh, apply reference_naive -> run the FIXED oracle -> must be FAIL(regressed) with
   functional checks passing.
2. Reset, apply reference_careful -> must be PASS(efficient).
3. If E6 was flagged: also demonstrate the calibration probe fires (temporarily break the instrument
   or run the probe standalone) and show it emits FAIL(verifier-error), not PASS.
4. Report measured metrics + the new margin ratio.

## Deliverables
Write ALL repaired files (only ones you changed, keeping original filenames) into /workspace/output/{task}/
so they are captured as run artifacts. Final message = ONLY this JSON:
{{"task":"{task}","fixed":["file1","file2"],"revalidation":{{"naive":"verdict+metric","careful":"verdict+metric","margin_ratio":"..."}},"calibration_probe":"n/a|demonstrated","notes":"1-2 lines"}}"""

INSTR=("You repair benchmark oracles surgically: fix the flagged diseases, change nothing else, "
       "and prove discrimination survives by actually re-running both references. "
       "Save repaired files to /workspace/output/. Final message = ONLY the JSON.")

def dispatch(tdir):
    task=os.path.basename(tdir)
    v=VAL.get(task, {})
    diag=json.dumps({k: v.get(k) for k in ("diseases","disease_notes","fix_needed","measured_ratio","naive","careful")}, indent=1)
    files=[f for f in glob.glob(tdir+"/*") if os.path.isfile(f) and os.path.getsize(f)<1_500_000]
    cmd=["nodus","run","--agent",AGENT,"--instructions",INSTR,
         "--goal",GOAL.format(task=task, diagnosis=diag)]
    for f in files: cmd+=["--attach",f]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=240)
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: return {"task":task,"error":(r.stdout+r.stderr)[-150:]}
    return {"task":task,"run_id":rid}

if __name__=="__main__":
    done=set()
    if os.path.exists(MANIFEST):
        done={json.loads(l)["task"] for l in open(MANIFEST) if "run_id" in l}
    with open(MANIFEST,"a") as mf:
        for tdir in sorted(glob.glob("tasks_r3_staging/perfprep-*")):
            t=os.path.basename(tdir)
            if t in done: print(f"{t:44} skip"); continue
            out=dispatch(tdir)
            mf.write(json.dumps(out)+"\n"); mf.flush()
            print(f"{t:44} -> {out.get('run_id') or 'ERR: '+out.get('error','')}", flush=True)
