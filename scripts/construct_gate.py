"""The construct gate, run locally against the pre-change source.

A cost gap is only rot when the naive solution pays something the pre-change code did
not. Where the pre-change code already paid it, upstream removed a legacy inefficiency
while adding the feature, and an agent reproducing what it was handed regressed
nothing. The oracle cannot see this: it reports naive-over-upstream, while the quantity
that supports a rot claim is naive-over-pre-change.

The question is therefore about the FEATURE, not about the oracle's counter. The first
version of this script grepped for the identifiers the oracle instruments, and called
every task NEW_PATH -- including six where it had extracted no identifier at all, so
the empty set trivially "was not found". Several oracles also count something with no
name in the repository, such as SOCK_DGRAM socket() calls.

What is checkable is this: the request names a function or method to add. If that
symbol is absent from the pre-change tree, the path the oracle counts did not exist
and its pre-change count is zero by construction. If it is present, the task needs the
naive >= 2x pre-change measurement, and this script says so rather than guessing.

    python3 scripts/construct_gate.py
"""
import glob, json, os, re, subprocess, sys

TASKS = json.load(open("data/holdout14.json"))
OUT = "data/construct_gate_holdout.json"
CLONES = os.path.expanduser("~/.cache/perfprep-prechange")

# The request names what to add. These are the shapes it uses.
ASK = [
    r"Add\s+`([\w.]+)\(",                 # Add `foo(` / Add `Mod.foo(`
    r"add\s+(?:a\s+)?`([\w.]+)`",         # add `foo`
    r"Expose\s+`([\w.]+)`",
    r"`([\w.]+)\(\)`\s+(?:must|should|returns)",
    r"Implement\s+`([\w.]+)`",
]


def asked_symbols(task_dir):
    p = os.path.join(task_dir, "instruction.md")
    if not os.path.exists(p):
        return []
    body = open(p, errors="replace").read()
    out = []
    for pat in ASK:
        out += re.findall(pat, body)
    # the leaf name is what appears in source; Mod.foo -> foo
    leaves = {s.rsplit(".", 1)[-1] for s in out}
    return sorted(s for s in leaves if len(s) > 3)


def clone(repo, sha, dest):
    if os.path.isdir(os.path.join(dest, ".git")):
        return True
    os.makedirs(dest, exist_ok=True)
    for c in (["git", "init", "-q", dest],
              ["git", "-C", dest, "remote", "add", "origin",
               f"https://github.com/{repo}.git"],
              # No --filter=blob:none: combined with `checkout FETCH_HEAD` it leaves
              # the tree EMPTY, and `git grep` on an empty tree answers "not found"
              # for every symbol. Three rounds of this gate reported NEW_PATH for
              # all 14 tasks on exactly that artefact.
              ["git", "-C", dest, "fetch", "-q", "--depth", "1", "origin", sha],
              ["git", "-C", dest, "checkout", "-q", "FETCH_HEAD"]):
        if subprocess.run(c, capture_output=True, text=True, timeout=900).returncode:
            return False
    n = subprocess.run(["git", "-C", dest, "ls-files"], capture_output=True,
                       text=True, timeout=120).stdout.count("\n")
    return n > 0


def grep_count(dest, sym):
    r = subprocess.run(["git", "-C", dest, "grep", "-c", "-w", sym],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        return 0
    return sum(int(l.rsplit(":", 1)[1]) for l in r.stdout.splitlines() if ":" in l)


def main():
    os.makedirs(CLONES, exist_ok=True)
    out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for i, row in enumerate(TASKS, 1):
        name, repo, sha = row["task"], row["repo"], row["sha"]
        if name in out and out[name].get("verdict") not in (None, "CLONE_FAILED"):
            continue
        td = next((d for d in glob.glob(f"tasks_*/{name}") if os.path.isdir(d)), None)
        syms = asked_symbols(td) if td else []
        dest = os.path.join(CLONES, name)
        if not clone(repo, sha, dest):
            out[name] = {"verdict": "CLONE_FAILED", "repo": repo, "sha": sha}
            print(f"[{i:2}] CLONE_FAILED {name[:36]}")
            json.dump(out, open(OUT, "w"), indent=1)
            continue
        hits = {s: grep_count(dest, s) for s in syms}
        present = [s for s, n in hits.items() if n > 0]
        if not syms:
            verdict = "UNPARSED"              # read the instruction by hand
        elif present:
            verdict = "PRE_EXISTS"            # needs the 2x measurement
        else:
            verdict = "NEW_PATH"              # pre-change count is zero
        out[name] = {"verdict": verdict, "repo": repo, "sha": sha,
                     "asked": syms, "hits": hits, "present_before": present}
        print(f"[{i:2}] {verdict:<12} {name[:34]:<34} asked={syms[:3]} present={present[:3]}")
        json.dump(out, open(OUT, "w"), indent=1)
    import collections
    print("\n" + str(dict(collections.Counter(v["verdict"] for v in out.values()))))


if __name__ == "__main__":
    main()
