"""Apply each agent patch to the Prettier before-state, run the idempotency oracle, revert.
Usage: python3 eval_apply.py   (evals all data/agentdiffs/prettier-19263_*.patch)
"""
import subprocess, glob, os, sys

REPO = "/tmp/prettier_pilot"

def sh(cmd, cwd=REPO):
    return subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)

def revert():
    sh("git checkout -- . && git clean -fdq -e node_modules")

def apply(patch):
    for cmd in (f"git apply --whitespace=nowarn '{patch}'", f"git apply --3way '{patch}'", f"patch -p1 < '{patch}'"):
        r = sh(cmd)
        if r.returncode == 0: return True, cmd
    return False, r.stderr[-200:]

if __name__ == "__main__":
    revert()
    patches = sorted(glob.glob("data/agentdiffs/prettier-19263_*.patch"))
    patches = [p for p in patches if os.path.getsize(p) > 0]
    for p in patches:
        ap = os.path.abspath(p)
        ok, info = apply(ap)
        tag = os.path.basename(p).replace(".patch", "")
        if not ok:
            print(f"=== {tag}: APPLY FAILED: {info}"); revert(); continue
        # bin/prettier.cjs reads src at runtime for this repo; run oracle directly
        r = subprocess.run(["python3", "scripts/eval_prettier.py", REPO],
                           capture_output=True, text=True,
                           cwd="/Users/aaronpang/orca/projects/Temporal Observability for Coding Agents")
        print(f"=== {tag} ({info.split()[0:2]}) ===")
        print(r.stdout.strip() or r.stderr[-300:])
        revert()
