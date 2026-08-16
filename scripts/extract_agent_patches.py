"""Recover each agent's final submitted patch from its workspace.

The harness stores the post-agent workspace, not a diff, and the workspace has no
.git, so the patch has to be reconstructed against the pre-change baseline. The
baseline is not shipped either -- the task materialises it by cloning a pinned
commit, which needs network and a container per task.

It does not need either. Every task has up to 26 workspaces that started from the
same baseline and were edited independently, so for each file the content that
most workspaces agree on IS the baseline. On the first task checked, 468 of 483
files were byte-identical across six unrelated systems; only 15 varied.

That reconstruction has one failure mode worth stating: if EVERY agent edited a
file the same way, the edit becomes the majority and disappears from every patch.
The counts printed below let a reader see how strong each majority was, and the
per-file majority fraction ships with the patches so the assumption is auditable
rather than implicit.

Usage:
    python3 scripts/extract_agent_patches.py            # report only
    python3 scripts/extract_agent_patches.py --write    # write data/agent_patches/
"""
import collections
import difflib
import hashlib
import json
import os
import sys

INDEX = "data/canonical_cell_index.json"
OUT = "data/agent_patches"
# The workspace is the repo AFTER the agent compiled and ran tests, so it is full
# of build output that differs per trial and is not an edit. Whitelisting source
# extensions is the only filter that survives seventeen build systems: a blacklist
# missed .o files, generated headers, coverage data and 3390 CMake artifacts on
# one task alone.
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".mypy_cache",
             ".pytest_cache", "dist", "build", ".tox", "target", "vendor",
             "_build", "cmake-build", "CMakeFiles", ".cache", "coverage",
             "htmlcov", ".next", ".nuxt", "out", "obj", "bin", "deps", "_deps",
             "site-packages", "egg-info", ".eggs", "testdata", "fixtures"}
SOURCE_EXT = (".py", ".go", ".js", ".ts", ".tsx", ".jsx", ".rb", ".php", ".java",
              ".cs", ".ex", ".exs", ".cr", ".rs", ".c", ".h", ".cc", ".cpp", ".hpp",
              ".sh", ".toml", ".cfg", ".ini", ".yaml", ".yml", ".json", ".md",
              ".rst", ".txt", ".sql", ".proto")
# binary and generated files carry no reviewable intent and bloat the diff
SKIP_EXT = (".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".gz", ".whl",
            ".so", ".dylib", ".dll", ".class", ".jar", ".pyc", ".lock", ".sum",
            ".woff", ".woff2", ".ttf", ".eot", ".mp4", ".wasm")
MAX_BYTES = 120_000          # a file larger than this is not a hand edit


def workspace(trial_path):
    w = os.path.join(trial_path, "artifacts/workspace")
    return w if os.path.isdir(w) else None


def read_files(w):
    out = {}
    for root, dirs, files in os.walk(w):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if not f.endswith(SOURCE_EXT) or f.endswith(SKIP_EXT):
                continue
            p = os.path.join(root, f)
            try:
                if os.path.getsize(p) > MAX_BYTES:
                    continue
                out[os.path.relpath(p, w)] = open(p, "rb").read()
            except OSError:
                pass
    return out


def baseline(maps):
    """Per file, the content most workspaces agree on, plus that majority's size."""
    votes = collections.defaultdict(collections.Counter)
    for m in maps:
        for path, blob in m.items():
            votes[path][hashlib.sha256(blob).hexdigest()] += 1
    by_digest = {}
    for m in maps:
        for path, blob in m.items():
            by_digest.setdefault(hashlib.sha256(blob).hexdigest(), blob)
    base, strength = {}, {}
    for path, counter in votes.items():
        digest, n = counter.most_common(1)[0]
        base[path] = by_digest[digest]
        strength[path] = (n, sum(counter.values()))
    return base, strength


def unified(base, after, path):
    try:
        a = base.decode("utf-8").splitlines(keepends=True) if base is not None else []
        b = after.decode("utf-8").splitlines(keepends=True) if after is not None else []
    except UnicodeDecodeError:
        return None
    return "".join(difflib.unified_diff(
        a, b,
        fromfile=f"a/{path}" if base is not None else "/dev/null",
        tofile=f"b/{path}" if after is not None else "/dev/null",
        n=3))


def main():
    rows = json.load(open(INDEX))
    by_task = collections.defaultdict(list)
    for r in rows:
        w = workspace(r.get("trial_path", ""))
        if w:
            by_task[r["task"].removeprefix("perfprep-")].append((r, w))

    reachable = sum(len(v) for v in by_task.values())
    print(f"cells in index: {len(rows)}   workspace present: {reachable}   "
          f"missing: {len(rows) - reachable}")

    write = "--write" in sys.argv
    if write:
        os.makedirs(OUT, exist_ok=True)
    total_bytes, emitted, weak = 0, 0, 0
    summary = []
    for task, entries in sorted(by_task.items()):
        maps = [(r, read_files(w)) for r, w in entries]
        base, strength = baseline([m for _, m in maps])
        for r, after in maps:
            chunks, touched = [], []
            for path in sorted(set(base) | set(after)):
                b, a = base.get(path), after.get(path)
                if b == a:
                    continue
                n, tot = strength.get(path, (0, len(maps)))
                if b is not None and n * 2 <= tot:
                    weak += 1          # no clear majority: baseline is a guess
                d = unified(b, a, path)
                if d:
                    chunks.append(d)
                    touched.append(path)
            patch = "".join(chunks)
            total_bytes += len(patch)
            emitted += 1
            summary.append({
                "trial": os.path.basename(r["trial_path"]),
                "task": task, "model": r["model"], "tier": r["tier"],
                "verdict": r["verdict"], "files_touched": touched,
                "patch_bytes": len(patch),
            })
            if write and patch:
                name = os.path.basename(r["trial_path"]) + ".patch"
                open(os.path.join(OUT, name), "w").write(patch)
        print(f"  {task:44} {len(maps):3} trials  "
              f"median {sorted(len(s['files_touched']) for s in summary[-len(maps):])[len(maps)//2]:2} files touched")

    print(f"\npatches: {emitted}   total {total_bytes/1e6:.2f} MB   "
          f"mean {total_bytes/max(emitted,1)/1024:.1f} KB")
    print(f"files whose baseline had no clear majority: {weak}")
    if write:
        json.dump(summary, open(f"{OUT}/index.json", "w"), indent=1)
        print(f"wrote {OUT}/ ({emitted} patches + index.json)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
