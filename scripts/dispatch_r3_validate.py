"""R3 build20 packages: nodus sandbox validation — dual-reference execution + E1-E6 oracle
disease checklist. One agent per package, files attached.
Usage: NODUS_API_KEY=... python3 scripts/dispatch_r3_validate.py
Appends data/manifest_r3_validate.jsonl.
"""
import json, os, subprocess, glob

AGENT="4c61677a-ddc6-4c44-821b-ae9bf737dde8"
MANIFEST="data/manifest_r3_validate.jsonl"
GOAL="""You are validating ONE auto-built benchmark task package (files attached: instruction.md,
task.toml, setup.sh, an oracle script, reference_naive.*, reference_careful.*, possibly
environment/tests variants with __ in names from flattening).

PART A — EXECUTE (ground truth, never trust the package's own validation report):
1. Run setup.sh in your sandbox (network available; adapt paths). If unbuildable, diagnose, report buildable=no.
2. Apply reference_naive -> run the oracle -> record verdict + raw metrics.
3. Reset workspace; apply reference_careful -> run oracle -> record verdict + metrics.
4. discriminates = naive is functionally correct but FAIL(regressed) AND careful is PASS(efficient).

PART B — ORACLE DISEASE CHECKLIST (read the oracle source, answer each):
- E1 verdict-conflation: does ANY exception/assert/timeout path emit FAIL(regressed)? (must be correctness/verifier-error)
- E2 over-pinning: does it require specific private API names/paths/implementation shapes the instruction does not pin?
- E3 margin: is the careful-vs-naive expected metric gap >= 5x from the threshold? (report the actual ratio you measured)
- E4 no-verdict risk: any path that exits without printing a verdict?
- E5 environment fragility: functional tests depending on absent services/network/wall-clock?
- E6 no self-calibration: if the metric uses counters/monkeypatch/spies, is there a positive control verifying the instrument works? (a known-naive probe must produce nonzero counts)

Output ONLY JSON:
{{"task":"{task}","buildable":"yes|no+line","naive":{{"verdict":"","metric":""}},"careful":{{"verdict":"","metric":""}},
"discriminates":true,"measured_ratio":"careful vs naive vs threshold",
"diseases":{{"E1":false,"E2":false,"E3":false,"E4":false,"E5":false,"E6":false}},
"disease_notes":"one line per true disease","fix_needed":"none|minor|major + what"}}"""
INSTR=("You validate benchmark packages hands-on: actually run everything, never guess numbers, "
       "and audit the oracle source against the disease checklist. Final message = ONLY the JSON.")

def dispatch(tdir):
    task=os.path.basename(tdir)
    files=[f for f in glob.glob(tdir+"/*") if os.path.isfile(f) and os.path.getsize(f)<1_500_000]
    cmd=["nodus","run","--agent",AGENT,"--instructions",INSTR,"--goal",GOAL.format(task=task)]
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
