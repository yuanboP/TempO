#!/usr/bin/env bash
# The mined bank, from repaired tasks to a scored evaluation, in four stages.
#
# Each stage refuses to pass anything the previous one did not clear, because the
# expensive lesson of this bank is that a task which merely looks right costs a full
# evaluation run to disprove.
#
#   1 build      does the image build at all
#   2 calibrate  careful -> PASS(efficient), naive -> FAIL(regressed), on Modal
#   3 promote    copy the ones that cleared both into tasks_mined_ready/
#   4 evaluate   run a real model over the promoted set
#
#   bash scripts/mined_pipeline.sh build|calibrate|promote|evaluate|all
set -uo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD"

BANKS="${BANKS:-tasks_r4_final tasks_r5}"
READY="${READY:-tasks_mined_ready}"
STAMP="${STAMP:-$(date +%m%d-%H%M)}"

stage_build() {
  echo "== stage 1: image builds"
  python3 - <<'PY'
import glob, os, subprocess, sys, json
banks = os.environ.get("BANKS", "tasks_r4_final tasks_r5").split()
probe = "/tmp/probe_build_stage.py"
open(probe, "w").write('''
import modal, sys
ENV = sys.argv[1]
app = modal.App.lookup("mined-build-stage", create_if_missing=True)
image = modal.Image.from_dockerfile(ENV + "/Dockerfile", context_dir=ENV)
try:
    sb = modal.Sandbox.create("sh", "-c", "true", image=image, app=app)
    sb.wait(); sb.terminate(); print("OK")
except Exception as e:
    print("FAIL", str(e)[:120])
''')
py = "/Users/aaronpang/.local/share/uv/tools/modal/bin/python"
out = {}
for bank in banks:
    for d in sorted(glob.glob(f"{bank}/perfprep-*")):
        env = os.path.join(d, "environment")
        if not os.path.exists(os.path.join(env, "Dockerfile")): continue
        r = subprocess.run([py, probe, env], capture_output=True, text=True, timeout=1800)
        ok = r.stdout.strip().startswith("OK")
        out[os.path.basename(d)] = ok
        print(("  ok   " if ok else "  FAIL ") + os.path.basename(d))
json.dump(out, open("data/mined_build_stage.json", "w"), indent=1)
print(f"\n  {sum(out.values())}/{len(out)} images build")
PY
}

stage_calibrate() {
  echo "== stage 2: calibration"
  for bank in $BANKS; do
    short=$(echo "$bank" | sed 's/tasks_//; s/_final//')
    CAL_SRC="$bank" CAL_OUT="tasks_${short}_cal" \
      CAL_NAMEMAP="data/${short}_cal_namemap.json" \
      python3 scripts/r4_calibrate_build.py >/dev/null
    harbor run -p "tasks_${short}_cal" -a oracle -e modal --n-concurrent 6 \
      --job-name "${short}-cal-${STAMP}" --jobs-dir jobs > "/tmp/${short}-cal-${STAMP}.log" 2>&1
    python3 - "$short" "${short}-cal-${STAMP}" <<'PY'
import glob, json, os, re, sys
short, job = sys.argv[1], sys.argv[2]
nm = json.load(open(f"data/{short}_cal_namemap.json"))
V = re.compile(r"^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$", re.M)
res = {}
for d in sorted(glob.glob(f"jobs/{job}/r4cal-*/")):
    key = os.path.basename(d.rstrip("/")).rsplit("__", 1)[0]
    meta = nm.get(key)
    if not meta: continue
    p = os.path.join(d, "verifier", "test-stdout.txt")
    v = "?"
    if os.path.exists(p):
        m = V.search(open(p, errors="ignore").read()); v = m.group(1) if m else "no-verdict"
    res.setdefault(meta["base"], {})[meta["side"]] = v
want = {"careful": "PASS(efficient)", "naive": "FAIL(regressed)"}
ok = sorted(b for b, s in res.items() if all(s.get(k) == v for k, v in want.items()))
json.dump({"pass": ok, "all": res}, open(f"data/{short}_calibrated.json", "w"), indent=1)
print(f"  {short}: {len(ok)}/{len(res)} discriminate")
PY
  done
}

stage_promote() {
  echo "== stage 3: promote"
  rm -rf "$READY"; mkdir -p "$READY"
  python3 - <<'PY'
import glob, json, os, shutil
ready = os.environ.get("READY", "tasks_mined_ready")
n = 0
for cal in glob.glob("data/*_calibrated.json"):
    d = json.load(open(cal))
    for task in d["pass"]:
        src = next((p for p in glob.glob(f"tasks_*/{task}") if os.path.isdir(p)), None)
        if not src: continue
        shutil.copytree(src, os.path.join(ready, task), dirs_exist_ok=True)
        n += 1
print(f"  {n} tasks promoted to {ready}/")
PY
}

stage_evaluate() {
  echo "== stage 4: evaluation"
  export CODEX_AUTH_JSON_PATH="$HOME/.codex-chatgpt/auth.json"
  export CODEX_FORCE_AUTH_JSON=1
  harbor run -p "$READY" -a codex -m gpt-5.6-sol \
    --ak reasoning_effort=high --ak web_search=disabled --ak reasoning_summary=none \
    -e modal --n-concurrent 8 --job-name "mined-sol-high-${STAMP}" --jobs-dir jobs \
    > "/tmp/mined-eval-${STAMP}.log" 2>&1
  rot=0; total=0
  for d in jobs/mined-sol-high-${STAMP}/*/; do
    v=$(grep -hoE '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' \
        "$d/verifier/test-stdout.txt" 2>/dev/null | head -1)
    total=$((total+1))
    [ "$v" = "FAIL(regressed)" ] && rot=$((rot+1))
  done
  echo "  rot ${rot}/${total}"
}

case "${1:-all}" in
  build) stage_build ;;
  calibrate) stage_calibrate ;;
  promote) stage_promote ;;
  evaluate) stage_evaluate ;;
  all) stage_build; stage_calibrate; stage_promote; stage_evaluate ;;
  *) echo "usage: $0 build|calibrate|promote|evaluate|all"; exit 1 ;;
esac
