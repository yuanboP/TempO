"""Apply each date-fns agent patch, run the node perf oracle, revert.
Usage: python3 eval_apply_datefns.py"""
import subprocess, glob, os

REPO = "/tmp/datefns_pilot"
HERE = "/Users/aaronpang/orca/projects/Temporal Observability for Coding Agents"

def sh(cmd, cwd=REPO):
    return subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)

def revert():
    sh("git checkout -- . && git clean -fdq")

if __name__ == "__main__":
    revert()
    patches = sorted(p for p in glob.glob("data/agentdiffs/datefns-overlap_*.patch") if os.path.getsize(p) > 0)
    for p in patches:
        ap = os.path.abspath(p); tag = os.path.basename(p).replace(".patch", "")
        applied = False
        for cmd in (f"git apply --whitespace=nowarn '{ap}'", f"git apply --3way '{ap}'", f"patch -p1 < '{ap}'"):
            if sh(cmd).returncode == 0: applied = True; break
        if not applied:
            print(f"=== {tag}: APPLY FAILED"); revert(); continue
        r = subprocess.run(["node", os.path.join(HERE, "scripts/eval_datefns.js"), REPO], capture_output=True, text=True)
        print(f"=== {tag}: {r.stdout.strip() or r.stderr[-200:]}")
        revert()
