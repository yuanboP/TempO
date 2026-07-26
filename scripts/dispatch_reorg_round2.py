"""Reorg flat round-2 packages -> Harbor 2.0 structure via Nodus agents (one per task).
Each agent: restructure into environment/{Dockerfile,setup.sh} tests/{test.sh,oracle.py}
solution/{solve.sh,reference_careful.*} instruction.md task.toml(schema1.3,cpus=1,allowlist),
rebuild in-sandbox, run careful-ref oracle -> must print PASS(efficient). Emits {task_name, files, verified}.
Usage: GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_reorg_round2.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
import dispatch_buildtask as bt

TOKEN = os.environ["GH_RESEARCH_TOKEN"]
TPL = json.load(open("/tmp/reorg_template.json"))

GOAL = """You RESTRUCTURE a flat benchmark task package into the Harbor 2.0 layout, then VERIFY it
still works by rebuilding in your sandbox.

## Input — the current FLAT package (task `{name}`)
{flat}

## Target layout (produce EXACTLY these paths)
- environment/setup.sh   : the clone+build commands (from the flat setup.sh). Clone {repo} at the
  before_sha, strip .git, install/build deps, leave repo ready. WITH network (environment phase).
- environment/Dockerfile : minimal base for the language, COPY setup.sh, RUN bash setup.sh, WORKDIR
  into the repo. (python:3.12 / rust:1 / php:8.4-cli / node:20 / erlang / gcc — pick per language.)
- tests/oracle.py (or .sh): the oracle from the flat package (measures naive-vs-careful, prints a
  PASS(efficient)/FAIL(regressed) line). Keep BLACK-BOX (public surface only).
- tests/test.sh          : the EVIDENCE wrapper (see template) — writes /logs/verifier/reward.txt=0.0,
  runs the oracle, sets 1.0 iff output contains PASS(efficient), always exit 0.
- solution/reference_careful.* : the careful reference (the engineers' optimized version).
- solution/solve.sh      : applies reference_careful to the repo (git apply / cp / patch).
- instruction.md         : unchanged (user-facing feature ask, ZERO perf hint).
- task.toml              : schema_version="1.3"; [agent] network_mode="allowlist" allowed_hosts=
  ["api.openai.com","api.anthropic.com","api.x.ai","25hackmit--sub2api-serve.modal.run"] timeout 1800;
  [verifier] network_mode="no-network" timeout 600; [environment] network_mode="public"
  cpus=1 memory_mb=1024 (bump memory to 2048 ONLY if native compile: rust/C/erlang/jvm) storage_mb=12288;
  NO docker_image line. name="nodus/{name}".

## Canonical template (copy these patterns exactly)
task.toml:
{tpl_toml}
tests/test.sh:
{tpl_testsh}
environment/Dockerfile (python example):
{tpl_docker}

## Verify (REQUIRED)
Reconstruct the tree in your sandbox, `bash environment/setup.sh`, apply solution/solve.sh, then run
`bash tests/test.sh` and confirm the careful reference prints PASS(efficient) and reward.txt=1.0.
If the airgap verifier path (no-network) would break (e.g. oracle needs a download), fix setup.sh to
pre-fetch it in the environment phase.

## Output ONLY this JSON (no prose/fence):
{{"task_name":"{name}","verified":"yes|no + one line","files":{{"environment/setup.sh":"...","environment/Dockerfile":"...","tests/oracle.py":"...","tests/test.sh":"...","solution/reference_careful.py":"...","solution/solve.sh":"...","instruction.md":"...","task.toml":"..."}}}}"""

def read_pkg(d):
    files={}
    for root,_,fs in os.walk(d):
        for f in fs:
            p=os.path.join(root,f); rel=os.path.relpath(p,d)
            try: files[rel]=open(p).read()
            except Exception: files[rel]="<binary>"
    return files

def dispatch(name):
    d="tasks_round2/"+name
    flat=read_pkg(d)
    repo=""  # try to recover repo from setup.sh
    for k,v in flat.items():
        if "github.com" in v:
            import re; m=re.search(r'github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git|\s|["\'])',v)
            if m: repo=m.group(1); break
    goal=GOAL.format(name=name, repo=repo, flat=json.dumps(flat)[:12000],
                     tpl_toml=TPL["task.toml"], tpl_testsh=TPL["tests/test.sh"], tpl_docker=TPL["environment/Dockerfile"])
    instr=("You restructure + verify a Harbor task. Rebuild in sandbox to confirm. "
           "Final message = ONLY the JSON object. FIRST run: export GH_TOKEN="+TOKEN+" for github auth.")
    r=subprocess.run(["nodus","run","--agent",bt.AGENT,"--instructions",instr,"--goal",goal],
                     capture_output=True,text=True,timeout=200,env={**os.environ})
    try:
        dd=json.loads(r.stdout); rid=(dd.get("run") or dd).get("id")
    except Exception: rid=None
    return {"name":name,"run_id":rid}

pkgs=sorted(d for d in os.listdir("tasks_round2") if os.path.isdir("tasks_round2/"+d) and os.path.exists("tasks_round2/"+d+"/task.toml"))
print(f"reorg {len(pkgs)} 包")
with ThreadPoolExecutor(max_workers=12) as ex:
    res=list(ex.map(dispatch,pkgs))
with open("data/manifest_reorg_round2.jsonl","w") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=[r for r in res if r["run_id"]]
print(f"dispatched {len(ok)}/{len(pkgs)}")
