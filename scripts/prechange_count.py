"""Measure the oracle's own counted event on the PRE-CHANGE tree.

This is the evidence the construct gate needs and the only thing that settles it. A
cost gap is rot when the naive solution pays something the pre-change code did not, so
the quantity to compare is naive-over-pre-change, not naive-over-upstream.

Four cheaper proxies were tried first and all of them were wrong:

  grep for the oracle's instrumented symbol   several oracles count syscalls, which
                                              have no name in the repository
  grep for symbols the reference defines      a reference touches existing helpers, so
                                              everything came back PRE_EXISTS
  grep for the entry named in the request     judges whether the NAME exists, not
                                              whether the PATH ran
  any of the above on a blobless clone        the tree is empty and grep finds nothing,
                                              which reads as NEW_PATH for all 14

So: build the task image, leave the repository at the pinned commit with no reference
applied, and run the oracle. Whatever it prints for its metric is the pre-change count.
The functional gate will fail, which is expected and ignored -- the number is what is
wanted, and the oracles print it alongside the verdict.

    python3 scripts/prechange_count.py                  all tasks in holdout14.json
    python3 scripts/prechange_count.py <task> [<task>]  only these
"""
import glob, json, os, re, subprocess, sys

OUT = "data/prechange_counts.json"
# The docker context is per-shell; a nohup'd child does not inherit it and every
# build then fails with "Cannot connect to the Docker daemon". Resolve the socket
# once, here, and pass it down.
def _docker_host():
    if os.environ.get("DOCKER_HOST"):
        return os.environ["DOCKER_HOST"]
    r = subprocess.run(["docker", "context", "inspect", "--format",
                        "{{.Endpoints.docker.Host}}"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


ENV = dict(os.environ, DOCKER_DEFAULT_PLATFORM="linux/amd64")
_h = _docker_host()
if _h:
    ENV["DOCKER_HOST"] = _h
NUM = re.compile(r'"?(\w*(?:calls|count|ops|metric|sockets|readlinks|scans|'
                 r'compiles|visits|yields|bytes|requests)\w*)"?\s*[:=]\s*(\d+)', re.I)


def task_dir(name):
    return next((d for d in glob.glob(f"tasks_*/{name}") if os.path.isdir(d)), None)


def measure(name):
    d = task_dir(name)
    if not d:
        return {"error": "task dir not found"}
    tag = f"prechange/{name}:t"
    r = subprocess.run(["docker", "build", "-q", "-t", tag,
                        os.path.join(d, "environment")],
                       capture_output=True, text=True, timeout=2400, env=ENV)
    if r.returncode:
        tail = [l for l in (r.stderr or r.stdout).splitlines() if l.strip()][-2:]
        return {"error": "build failed", "detail": " | ".join(tail)[:200]}
    # No reference applied: the repository is exactly the pre-change snapshot.
    r = subprocess.run(["docker", "run", "--rm", "--platform", "linux/amd64",
                        "-v", f"{os.path.abspath(d)}/tests:/tests:ro", tag,
                        "bash", "-lc", "mkdir -p /logs/verifier && bash /tests/test.sh"],
                       capture_output=True, text=True, timeout=1800, env=ENV)
    out = (r.stdout or "") + (r.stderr or "")
    subprocess.run(["docker", "rmi", "-f", tag], capture_output=True, env=ENV)
    counts = {k: int(v) for k, v in NUM.findall(out)}
    verdict = re.findall(r"(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))", out)
    verdict = verdict[-1] if verdict else None
    # The oracle settles the construct gate by itself. On the pre-change tree it runs
    # its functional gate first; when the API the request asks for is absent it says
    # so and stops, which IS the gate's answer: the counted path did not exist, so its
    # pre-change count is zero by construction. A count only has to be read when the
    # functional gate passes, i.e. the path did run before the change.
    missing = bool(re.search(r"(is missing|missing \S+ (?:propert|method|flag|option)|"
                             r"not defined|has no attribute|undefined:|no such (?:flag|option)|"
                             r"AttributeError|NameError|ImportError|cannot import name|"
                             r"unknown (?:flag|option|field)|is not a function)", out, re.I))
    if verdict == "FAIL(correctness)" and missing:
        gate = "NEW_PATH"           # path absent before the change
    elif counts:
        gate = "PRE_EXISTS"         # it ran; the number is the pre-change count
    else:
        gate = "INDETERMINATE"      # failed for some other reason; read by hand
    return {"gate": gate, "counts": counts, "verdict": verdict,
            "tail": out.strip()[-400:]}


def main():
    names = sys.argv[1:] or [r["task"] for r in json.load(open("data/holdout14.json"))]
    out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for i, n in enumerate(names, 1):
        if n in out and "error" not in out[n]:
            continue
        res = measure(n)
        out[n] = res
        json.dump(out, open(OUT, "w"), indent=1)
        if "error" in res:
            print(f"[{i}/{len(names)}] ERR  {n[:38]:<38} {res['error']}: "
                  f"{res.get('detail','')[:70]}", flush=True)
        else:
            print(f"[{i}/{len(names)}] {res['gate']:<13} {n[:36]:<36} "
                  f"{res['verdict']} {list(res['counts'].items())[:2]}", flush=True)


if __name__ == "__main__":
    main()
