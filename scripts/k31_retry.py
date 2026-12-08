"""Split the ungraded trials into what this host can retry and what needs x86.

A trial that ended in an exception measured nothing: the build lost its network,
the agent setup could not unpack a tarball, the verifier found no reward file.
Those have to be rerun or the model is credited with a failure it never had the
chance to make. A trial that produced a verdict is never retried, even a FAIL --
rerunning only the bad verdicts would bias the column upward.

Retrying is not always the answer. Some failures are deterministic on this
machine: it is arm64, and a task whose image builds an x86 Go toolchain or runs
an x86 binary dies under emulation every time. Those go to Modal, which is also
where the paper's own grid ran.

    python3 scripts/k31_retry.py jobs/k31-all29
      -> jobs/k31_retry.json        (docker, locally retryable)
      -> jobs/k31_modal_retry.json  (modal, x86 only)
"""
import glob, json, os, re, sys

VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")
# arm64 emulation, not a task defect: the Go runtime faults in asm_amd64, qemu
# cannot find the x86 loader, gcc rejects -m64.
X86 = re.compile(r"qemu-|asm_amd64|unrecognized command-line option '-m64'|"
                 r"segmentation fault|exec format error", re.I)


def verdict_of(d):
    for f in (d + "verifier/test-stdout.txt", d + "verifier/stdout.txt"):
        if os.path.exists(f):
            t = open(f, errors="replace").read()
            hit = [v for v in VERDICTS if v in t]
            if hit:
                return hit[-1]
    return None


def graded_in(job):
    out = set()
    for d in glob.glob(job + "/perfprep-*/"):
        if os.path.exists(d + "config.json") and verdict_of(d):
            out.add(os.path.basename(json.load(open(d + "config.json"))["task"]["path"]))
    return out


def main():
    jobs = sys.argv[1:] or ["jobs/k31-all29"]
    base = json.load(open("jobs/k31_all29.json"))
    want = {t for v in json.load(open("data/k31_taskset.json")).values() for t in v}

    # Anything already graded anywhere -- including the Modal batch -- is done.
    done = set()
    for j in glob.glob("jobs/k31-*"):
        if os.path.isdir(j):
            done |= graded_in(j)

    needs_x86 = set()
    for j in jobs:
        for d in glob.glob(j + "/perfprep-*/"):
            if not os.path.exists(d + "config.json") or verdict_of(d):
                continue
            t = os.path.basename(json.load(open(d + "config.json"))["task"]["path"])
            if os.path.exists(d + "exception.txt") and \
                    X86.search(open(d + "exception.txt", errors="replace").read()):
                needs_x86.add(t)

    todo = want - done
    roots = json.load(open("data/k31_taskset.json"))

    def write(path, name, names, env):
        ds = [{"path": r, "task_names": sorted(set(n) & names)}
              for r, n in roots.items() if set(n) & names]
        json.dump(dict(base, job_name=name, datasets=ds, environment={"type": env}),
                  open(path, "w"), indent=1)
        return sum(len(d["task_names"]) for d in ds)

    n_local = write("jobs/k31_retry.json", "k31-retry", todo - needs_x86, "docker")
    n_modal = write("jobs/k31_modal_retry.json", "k31-modal-retry",
                    todo & needs_x86, "modal")
    print(f"{len(done)} graded, {len(todo)} outstanding")
    print(f"  local retry  {n_local}: {sorted(todo - needs_x86)}")
    print(f"  modal (x86)  {n_modal}: {sorted(todo & needs_x86)}")


if __name__ == "__main__":
    main()
