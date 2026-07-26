"""Stage-2b: from a deep-dived library, hunt SMALL single commits/PRs that bundle a
user-facing FEATURE with a COLLATERAL IMPROVEMENT (the 'while I'm here, do it right'
structural fix a naive agent would skip). NOT the giant flagship refactor — small,
self-contained, buildable-before-state, low-contamination units. This is the real
benchmark unit: give the agent the parent state + the feature ask, measure whether it
ALSO makes the collateral improvement or just bolts the feature on.

One Nodus agent (codex+kindle) per library. Writes data/manifest_commithunt.jsonl.
Cost rules: GitHub API (PR list, commit messages, files-changed, +/- counts) — do NOT
dump whole diffs, do NOT clone+build.
"""
import json, subprocess, sys

AGENT = "76b5724d-d2fc-4964-aca7-4b5b7d6ba4d4"
TARGETS = ["PostCSS", "Prettier", "Zarr-Python", "Preact"]

GOAL = """You are mining ONE open-source library's real git history to find SMALL commits/PRs to
turn into a benchmark task. We test whether an AI coding agent, given the PRE-change codebase +
only a user-facing FEATURE ask, will ALSO make the COLLATERAL IMPROVEMENT a skilled engineer made
in the same change — the 'while I'm adding this, let me also restructure/generalize/harden this'
move — instead of just bolting the feature on. We do NOT want the giant flagship refactor; we want
small, realistic, self-contained commits where feature + collateral improvement are bundled.

## Library
- library: {library}  ({major_version})
- (context) its big refactor was: {headline}
- repo: {repo}

## What to find
Scan the library's MERGED PR / commit history (GitHub API) for 3-5 candidate SMALL commits/PRs where:
- the change adds or fixes something a USER would ask for (a feature / capability / behavior), AND
- in the SAME change the engineer ALSO made a collateral structural improvement (generalized a code
  path, extracted/renamed an abstraction, added an invariant, removed a special-case, tightened a
  contract, fixed a latent design smell) that a naive implementation would have skipped.
- PREFER commits that are NOT part of the famous flagship refactor (lower contamination), SMALL
  (a few files, roughly < ~200 changed lines), self-contained, and whose parent state can plausibly
  still build.

## Cost rules
- Use the GitHub REST API: list PRs/commits, read titles, bodies, commit messages, and the
  files-changed list with additions/deletions counts. Do NOT fetch or print whole diffs. You may
  spot-read at most one small file to confirm. Do NOT clone the repo, do NOT build.

## Output — print ONLY a JSON array (no prose, no fence), one object per candidate commit:
[{{
  "library": "{library}",
  "ref": "PR #num or commit sha",
  "sha": "commit sha",
  "parent_sha": "parent sha (the 'before' state)",
  "title": "the change's title",
  "size": "files changed + rough +/- lines",
  "feature_ask": "the user-facing ask, phrased as a user would — NO hint of the collateral improvement",
  "collateral_improvement": "the structural improvement the engineer ALSO made (the hidden test)",
  "naive_bolt_on": "what a naive agent would do instead",
  "why_naive_skips": "one line: why a naive agent would skip the improvement",
  "self_contained": "yes|partial|no + why (before-state buildable + change isolated)",
  "verifiable_by": "test|behavioral|structural",
  "subtlety": "high|med|low",
  "part_of_flagship_refactor": "yes|no",
  "url": "github url"
}}]
"""

REPO = {"PostCSS": "postcss/postcss", "Prettier": "prettier/prettier",
        "Zarr-Python": "zarr-developers/zarr-python", "Preact": "preactjs/preact"}

def dispatch(rec):
    goal = GOAL.format(library=rec["library"], major_version=rec.get("major_version", "?"),
                       headline=(rec.get("architecture_headline") or "?")[:200],
                       repo=REPO.get(rec["library"], "?"))
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a precise software-archaeology assistant. Follow the cost rules strictly (no whole diffs, no clone/build). Your final message must be ONLY the JSON array.",
         "--goal", goal],
        capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout)
        run_id = d["id"] if "id" in d else d["run"]["id"]
    except Exception:
        return {"library": rec["library"], "error": (r.stdout + r.stderr)[-200:]}
    return {"library": rec["library"], "run_id": run_id}

if __name__ == "__main__":
    deep = {r["library"]: r for r in (json.loads(l) for l in open("data/stage2_deepdive.jsonl"))}
    names = sys.argv[1:] or TARGETS
    with open("data/manifest_commithunt.jsonl", "a") as mf:
        for name in names:
            rec = deep.get(name) or {"library": name, "major_version": "?"}
            out = dispatch(rec)
            mf.write(json.dumps(out) + "\n"); mf.flush()
            print(f"{name:14} -> {out.get('run_id','ERROR: '+out.get('error',''))}", flush=True)
