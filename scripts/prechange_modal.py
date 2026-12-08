"""Measure the pre-change count on Modal, for the tasks this host cannot build.

Five of the fourteen held-out tasks cannot be measured locally: the machine is arm64
and their images are x86. Under emulation the Go toolchain segfaults, the Elixir build
fails, and a 3106-file clone times out. None of that is a defect in the task -- Modal
runs them natively, which is where the paper's own grid ran.

Same question as scripts/prechange_count.py: build the image, leave the repository at
the pinned commit with no reference applied, run the oracle, and read what it says. If
the functional gate reports the requested API missing, the counted path did not exist
before the change and its pre-change count is zero by construction.

    harbor-python scripts/prechange_modal.py          all five
    harbor-python scripts/prechange_modal.py <task>   just one
"""
import glob, json, os, re, sys

import modal

OUT = "data/prechange_counts.json"
MISSING = re.compile(
    r"(is missing|missing \S+ (?:propert|method|flag|option)|not defined|"
    r"has no attribute|undefined:|no such (?:flag|option)|AttributeError|NameError|"
    r"ImportError|cannot import name|unknown (?:flag|option|field)|is not a function|"
    # compiled languages say the same thing with a type error: the probe cannot be
    # built because the signature it calls does not exist yet
    r"failed to compile|no matching function|too many arguments|undeclared identifier|"
    r"candidate: .*\bBlink\(|has no member named)",
    re.I)
NUM = re.compile(r'"?(\w*(?:calls|count|ops|metric|sockets|readlinks|scans|compiles|'
                 r'visits|yields|bytes|requests)\w*)"?\s*[:=]\s*(\d+)', re.I)
VERDICT = re.compile(r"(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))")


def task_dir(name):
    return next((d for d in glob.glob(f"tasks_*/{name}") if os.path.isdir(d)), None)


def measure(app, name):
    d = task_dir(name)
    if not d:
        return {"error": "task dir not found"}
    # context_dir, or every COPY in the Dockerfile fails with
    # "copy_tree: source path does not exist".
    img = modal.Image.from_dockerfile(
        os.path.join(d, "environment", "Dockerfile"),
        context_dir=os.path.join(d, "environment"))
    img = img.add_local_dir(os.path.join(d, "tests"), "/tests", copy=True)
    try:
        with modal.enable_output():
            sb = modal.Sandbox.create(
                "bash", "-lc", "mkdir -p /logs/verifier && bash /tests/test.sh",
                app=app, image=img, timeout=1800)
            sb.wait()
            out = sb.stdout.read() + sb.stderr.read()
    except Exception as exc:
        return {"error": f"{type(exc).__name__}", "detail": str(exc)[:200]}
    counts = {k: int(v) for k, v in NUM.findall(out)}
    v = VERDICT.findall(out)
    v = v[-1] if v else None
    if v == "FAIL(correctness)" and MISSING.search(out):
        gate = "NEW_PATH"
    elif counts:
        gate = "PRE_EXISTS"
    else:
        gate = "INDETERMINATE"
    return {"gate": gate, "counts": counts, "verdict": v, "tail": out.strip()[-500:],
            "measured_on": "modal"}


def main():
    names = sys.argv[1:] or json.load(open("data/unmeasured5.json"))
    out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    app = modal.App("perfprep-prechange")
    with app.run():
        for i, n in enumerate(names, 1):
            res = measure(app, n)
            out[n] = {**out.get(n, {}), **res}
            json.dump(out, open(OUT, "w"), indent=1)
            print(f"[{i}/{len(names)}] {res.get('gate', res.get('error')):<14} "
                  f"{n[:38]:<38} {res.get('verdict')} "
                  f"{list(res.get('counts', {}).items())[:2]}", flush=True)


if __name__ == "__main__":
    main()
