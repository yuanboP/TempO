"""Recover why a task's image will not build.

Harbor reports every image failure as `RemoteError: Image build failed` with the
build log discarded, so sixty-eight tasks were sitting in the reject pile with no
cause attached. Modal will print the log if you ask it to, one build at a time.

    python3 scripts/dockerfile_errors.py tasks_r7_recal
"""
import glob, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor, as_completed

PY_BIN = "/Users/aaronpang/.local/share/uv/tools/harbor/bin/python3"
ONE = os.path.join(os.path.dirname(__file__), "_dbg_one.py")


def build(task):
    r = subprocess.run([PY_BIN, ONE, f"{task}/environment/Dockerfile"],
                       capture_output=True, text=True, timeout=1800)
    out = r.stdout + r.stderr
    if "BUILD OK" in out:
        return os.path.basename(task), {"ok": True}
    m = re.search(r'failed to run builder command "(.*?)": container exit status', out, re.S)
    tail = [l for l in out.splitlines() if l.strip()][-6:]
    return os.path.basename(task), {"ok": False,
                                    "failing_command": (m.group(1)[:600] if m else ""),
                                    "tail": "\n".join(tail)[-900:]}


if __name__ == "__main__":
    root = sys.argv[1]
    tasks = sorted(glob.glob(f"{root}/perfprep-*"))
    out_path = "data/dockerfile_errors.json"
    out = json.load(open(out_path)) if os.path.exists(out_path) else {}
    todo = [t for t in tasks if os.path.basename(t) not in out]
    print(f"rebuilding {len(todo)} images with output enabled")
    # as_completed, not map: map yields in submission order, so one slow build holds
    # back every result behind it and the file stays empty for twenty minutes.
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(build, t) for t in todo]
        for i, fut in enumerate(as_completed(futs), 1):
            name, rec = fut.result()
            out[name] = rec
            json.dump(out, open(out_path, "w"), indent=1)
            if i % 10 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    bad = {k: v for k, v in out.items() if not v.get("ok")}
    print(f"  {len(out) - len(bad)} build fine, {len(bad)} fail")
