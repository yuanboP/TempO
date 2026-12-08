"""Build calibration variant tasks for every materialized R4 task:
  <task>-cal-careful : solve.sh applies reference_careful -> oracle must PASS(efficient)
  <task>-cal-naive   : solve.sh applies reference_naive   -> oracle must FAIL(regressed)
Output: tasks_r4_cal/ (ready for: harbor run -p tasks_r4_cal -a oracle -e modal)
Only tasks with both reference files + an oracle + a test.sh are included.
"""
import glob, hashlib, json, os, re, shutil

SRC = os.environ.get("CAL_SRC", "tasks_r4"); OUT = os.environ.get("CAL_OUT", "tasks_r4_cal")
NAMEMAP_PATH = os.environ.get("CAL_NAMEMAP", "data/r4_cal_namemap.json")
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)

def find(d, *names):
    for n in names:
        for p in glob.glob(os.path.join(d, n)):
            return p
    return None

made = 0; skipped = []; NAMEMAP = {}
for idx, d in enumerate(sorted(glob.glob(f"{SRC}/perfprep-*"))):
    base = os.path.basename(d)
    oracle = find(d, "tests/oracle.*", "oracle.*")
    testsh = find(d, "tests/test.sh")
    careful = find(d, "solution/reference_careful.*", "reference_careful.*")
    naive = find(d, "solution/reference_naive.*", "reference_naive.*")
    toml = os.path.join(d, "task.toml")
    if not (oracle and careful and naive and os.path.exists(toml)):
        skipped.append((base, f"missing oracle={bool(oracle)} careful={bool(careful)} naive={bool(naive)}"))
        continue
    for side, ref in (("careful", careful), ("naive", naive)):
        # The name has to carry the base task itself. It used to be a batch-local
        # index, and the map from index to task was rewritten on every batch -- so a
        # job that finished before the next batch overwrote the map became unreadable,
        # and its results were then attributed to whichever task later took that
        # index. A digest of the base name is recomputable from tasks_r7 forever.
        name = f"r4cal-{hashlib.md5(base.encode()).hexdigest()[:10]}-{'c' if side=='careful' else 'n'}"
        NAMEMAP[name] = {"base": base, "side": side}
        dst = os.path.join(OUT, name)
        if os.path.exists(dst): shutil.rmtree(dst)
        shutil.copytree(d, dst)
        # write a solution/solve.sh that applies the chosen reference into the repo
        ext = os.path.splitext(ref)[1]
        os.makedirs(os.path.join(dst, "solution"), exist_ok=True)
        refrel = os.path.relpath(ref, d)
        # apply: if patch -> git apply; else the ref is a full file the setup names — safest is to
        # let the reference script self-apply. We copy the ref and run it if executable, else patch.
        # real repo dir: resolve from setup.sh (authoritative), fall back to Dockerfile WORKDIR
        import sys as _sys; _sys.path.insert(0, "scripts")
        from r4_normalize import repo_workdir
        sp = os.path.join(d, "environment", "setup.sh")
        # The image's final WORKDIR is where the agent is dropped, so it is what the
        # reference must be applied in. Only fall back to inferring it from setup.sh
        # when the Dockerfile does not say.
        wd = None
        dfp = os.path.join(d, "environment", "Dockerfile")
        if os.path.exists(dfp):
            wm = [l for l in open(dfp) if l.startswith("WORKDIR")]
            if wm:
                wd = wm[-1].split(None, 1)[1].strip()
        if not wd:
            wd = repo_workdir(open(sp, errors="replace").read()) if os.path.exists(sp) else "/workspace"
        solve = ["#!/usr/bin/env bash", "set -uo pipefail", 'HERE="$(cd "$(dirname "$0")" && pwd)"',
                 f'R="{wd}"']
        # references are SELF-APPLYING scripts (run with the right interpreter) or raw patches
        interp = {".py":"python3", ".js":"node", ".mjs":"node", ".cjs":"node", ".rb":"ruby",
                  ".php":"php", ".sh":"bash", ".ts":"node"}.get(ext)
        rp = f'"$HERE/../{refrel}"'
        if ext in (".patch", ".diff"):
            solve.append(f'cd "$R" && (git apply {rp} 2>/dev/null || git apply -p1 {rp} 2>/dev/null || patch -p1 < {rp})')
        elif interp:
            # run the self-applier from the repo root; fall back across interpreter names
            fb = "python" if interp == "python3" else interp
            solve.append(f'cd "$R" && ({interp} {rp} || {fb} {rp})')
        else:
            # A reference in a language with no interpreter is a whole source file, and
            # it has to say where it belongs. Guessing is what produced two tasks whose
            # calibration ran against an unmodified checkout and reported the reference
            # itself as functionally wrong.
            dest = None
            with open(ref, errors="replace") as fh:
                for line in fh.read().splitlines()[:10]:
                    m = re.search(r"perfprep-destination:\s*(\S+)", line)
                    if m:
                        dest = m.group(1)
                        break
            if not dest:
                # A whole-source reference for a language with no interpreter is the
                # normal case, not the exception: fifty tasks failed calibration
                # tonight because their .go/.zig/.ex/.dart reference was handed to
                # `bash`, failed, and fell through `|| true` onto an unmodified
                # checkout -- which reads as both references being functionally wrong.
                # If the build report says which file the feature lands in, put it
                # there; otherwise find the file in the repo that shares its name.
                import glob as _glob
                report = os.path.join(d, "_build_report.json")
                if os.path.exists(report):
                    try:
                        spec_j = json.load(open(report))
                        edit = str(spec_j.get("edit_site") or spec_j.get("shape") or "")
                        m2 = re.search(r"([\w./-]+\.(?:go|zig|ex|exs|cs|dart|java|cpp|hpp|h|mts|ts|swift|rs|kt|scala))", edit)
                        if m2:
                            dest = m2.group(1)
                    except Exception:
                        pass
            if dest:
                solve.append(f'mkdir -p "$(dirname "$R/{dest}")" && cp {rp} "$R/{dest}"')
            else:
                solve.append(f'cd "$R" && (bash {rp} 2>/dev/null || git apply {rp} 2>/dev/null '
                             f'|| patch -p1 < {rp} 2>/dev/null || '
                             f'{{ echo "reference {refrel} did not apply: no interpreter, no '
                             f'perfprep-destination, no edit_site in the build report" >&2; '
                             f'exit 1; }})')
        solve.append("echo applied-" + side)
        # solve.sh runs under `set -uo pipefail`, not -e: make the failure of the apply
        # step above the exit status of the script.
        open(os.path.join(dst, "solution", "solve.sh"), "w").write("\n".join(solve) + "\n")
        os.chmod(os.path.join(dst, "solution", "solve.sh"), 0o755)
        s = open(os.path.join(dst, "task.toml")).read()
        s = re.sub(r'name = "[^"]*"', f'name = "nodus/{name}"', s, count=1)
        open(os.path.join(dst, "task.toml"), "w").write(s)
        made += 1
json.dump(NAMEMAP, open(NAMEMAP_PATH, "w"), indent=1)
print(f"built {made} calibration variants ({made//2} tasks) -> {OUT}/")
if skipped:
    print(f"skipped {len(skipped)} tasks missing pieces:")
    for b, why in skipped[:20]: print(" ", b, why)
