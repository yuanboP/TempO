"""Does the careful reference still grade PASS(efficient) after an image change?

Any edit to a task's environment has to clear this before the task's verdicts
count. The reference patch is fixed and the oracle is fixed, so the only thing
that can move the verdict is the image -- which is exactly what was changed. A
reference that no longer passes means the instrument moved, and every verdict
measured against it is about the image rather than about the patch.

Runs on Modal because the host is arm64 and several of these images are x86, and
because the local box is usually busy with the evaluation itself. Modal bills per
second for the sandbox; one task is a single build plus one oracle run.

    harbor-python scripts/careful_check.py perfprep-cement-file-log
"""
import glob, json, os, re, sys

import modal

OUT = "data/careful_check.json"
VERDICT = re.compile(r"(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))")
NUM = re.compile(r'"?(\w*(?:records|calls|count|ops|metric|sockets|readlinks|scans|'
                 r'compiles|visits|yields|bytes|requests)\w*)"?\s*[:=]\s*(\d+)', re.I)


def task_dir(name):
    for d in glob.glob(f"tasks_*/{name}"):
        if os.path.isdir(d) and os.path.isdir(d + "/solution"):
            return d
    return None


def check(app, name):
    d = task_dir(name)
    if not d:
        return {"error": "task dir not found"}
    img = modal.Image.from_dockerfile(
        os.path.join(d, "environment", "Dockerfile"),
        context_dir=os.path.join(d, "environment"))
    img = (img.add_local_dir(os.path.join(d, "tests"), "/tests", copy=True)
              .add_local_dir(os.path.join(d, "solution"), "/solution", copy=True))
    try:
        with modal.enable_output():
            sb = modal.Sandbox.create(
                "bash", "-lc",
                "set -e; mkdir -p /logs/verifier; bash /solution/solve.sh; "
                "bash /tests/test.sh",
                app=app, image=img, timeout=2400)
            sb.wait()
            out = sb.stdout.read() + sb.stderr.read()
    except Exception as exc:
        return {"error": type(exc).__name__, "detail": str(exc)[:300]}
    v = VERDICT.findall(out)
    return {"verdict": v[-1] if v else None,
            "counts": {k: int(x) for k, x in NUM.findall(out)},
            "passes": bool(v) and v[-1] == "PASS(efficient)",
            "tail": out.strip()[-600:]}


def main():
    names = sys.argv[1:]
    if not names:
        raise SystemExit("name a task")
    out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    app = modal.App("perfprep-careful-check")
    with app.run():
        for n in names:
            r = check(app, n)
            out[n] = r
            json.dump(out, open(OUT, "w"), indent=1)
            print(f"{'PASS' if r.get('passes') else 'NOT PASS':<9} {n[:44]:<44} "
                  f"{r.get('verdict') or r.get('error')} "
                  f"{list(r.get('counts', {}).items())[:3]}", flush=True)


if __name__ == "__main__":
    main()
