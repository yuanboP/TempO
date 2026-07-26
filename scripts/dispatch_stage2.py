"""Stage-2: deep-dive a shortlist of libraries' major-version refactors. For each,
find the commit/PR boundary (+ parent = pre-refactor 'before' state), sanitize the
user-facing feature prompt, and ENUMERATE the supporting improvement points — the
discrete architectural sub-decisions the engineers made, which become the graded
rubric ('would a naive agent think of this?'). One Nodus agent (codex+kindle) per
library. Writes data/manifest_stage2.jsonl.

Frame (per user 2026-07-20): repos need NOT be perf libraries. The point is that
when adding a feature, engineers continuously refactor architecture; we test whether
the agent independently realizes those sub-decisions. Cost guard: agents read PROSE
(PR body, commit msgs, review discussion, design docs, changelog) + targeted files
via GitHub API — they must NOT dump whole diffs into context, and must NOT clone+build.
"""
import json, subprocess, sys

AGENT = "76b5724d-d2fc-4964-aca7-4b5b7d6ba4d4"  # codex + kindle-alpha-api
SHORTLIST = ["PostCSS", "npm", "Prettier", "Preact", "Composer", "Zarr", "TypeScript", "Ibis"]

GOAL = """You are deep-diving ONE real open-source major-version refactor to turn it into a
benchmark task. We test whether an AI coding agent, given only a high-level FEATURE goal on the
PRE-refactor codebase, will AUTONOMOUSLY perform the instrumental architecture refactor a skilled
engineer did — and, crucially, whether it independently thinks of the many SUPPORTING IMPROVEMENT
POINTS the engineers made underneath that refactor (the details that used to require a human
engineer). The repos need not be performance libraries; the point is that shipping the feature
well required architectural work the maintainers did on their own.

## Library (from our prior scan)
- library: {library}
- version boundary: {major_version}
- feature it was done for: {feature_trigger}
- the architecture move (headline): {refactor_oneline}
- starting source: {source}

## Your job
1. Locate the SPECIFIC PR(s)/commit(s) that landed this refactor. Give URLs and, if you can, the
   merge/tag commit (post-refactor) and the PARENT commit or tag that represents the PRE-refactor
   'before' state we would hand an agent. Use the GitHub API / release notes / changelog.
2. Write the FEATURE PROMPT: the goal phrased as a product owner / user would ask it — a few
   sentences, with NO hint of the architecture solution (do not name the refactor, the pattern,
   or the internal modules). This is what we give the agent.
3. Enumerate the SUPPORTING IMPROVEMENT POINTS: the discrete sub-decisions / optimizations /
   architectural details the engineers made under this refactor. Aim for 5-12. Each is a thing a
   skilled engineer would realize but a naive agent might miss. Derive them from the PR body,
   commit messages, code-review discussion, design docs, and changelog — read PROSE, do not dump
   whole diffs. For each point give: what it is, why it was needed, subtlety (would a naive agent
   miss it? high/med/low), and how it could be individually verified (test / benchmark / structural / behavioral).
4. Judge BUILDABILITY of the parent (pre-refactor) commit today: toolchain/deps era, one-line risk.
5. Re-check CONTAMINATION at this granularity (how likely an agent has memorized these exact points).
6. Judge SESSION-FEASIBILITY: could an agent plausibly redo this refactor in one working session?
   (yes/partial/no + why — e.g. 'no: requires introducing a Rust parser toolchain').

## Cost rules
- Use the GitHub REST API (commits, PRs, compare, contents) and the release/design docs. Read
  descriptions, messages, and review threads. Do NOT fetch or print entire diffs. Spot-read at most
  a few specific files if a point needs confirming. Do NOT clone the repo, do NOT build.

## Output — print ONLY this JSON object (no prose, no markdown fence):
{{
 "library": "{library}",
 "major_version": "{major_version}",
 "refactor_pr": ["url or #num", "..."],
 "landed_commit": "sha or tag (post-refactor) or null",
 "parent_commit": "sha or tag (pre-refactor 'before') or null",
 "feature_prompt": "user-facing goal, NO architecture hint",
 "architecture_headline": "the big refactor move (the hidden answer)",
 "supporting_points": [
   {{"point": "short name", "what": "...", "why": "...", "subtlety": "high|med|low", "verifiable_by": "test|benchmark|structural|behavioral"}}
 ],
 "metrics": "measured improvements if stated (numbers + source) or null",
 "buildability": {{"grade": "high|med|low", "toolchain": "...", "risk": "one line"}},
 "contamination_recheck": "high|med|low + note",
 "session_feasible": "yes|partial|no + why",
 "sources": ["url", "..."]
}}
"""

def rec_for(name, rows):
    m = [r for r in rows if name.lower() in (r.get("library") or "").lower()]
    return m[0] if m else None

def dispatch(rec):
    goal = GOAL.format(library=rec["library"], major_version=rec.get("major_version", "?"),
                       feature_trigger=rec.get("feature_trigger", "?"),
                       refactor_oneline=rec.get("refactor_oneline", "?"),
                       source=rec.get("source", "?"))
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a precise software-archaeology research assistant. Complete the goal. Follow the cost rules strictly (no whole diffs, no clone/build). Your final message must be ONLY the JSON object.",
         "--goal", goal],
        capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout)
        run_id = d["id"] if "id" in d else d["run"]["id"]
    except Exception:
        return {"library": rec["library"], "error": (r.stdout + r.stderr)[-200:]}
    return {"library": rec["library"], "run_id": run_id}

if __name__ == "__main__":
    rows = [json.loads(l) for l in open("data/libhunt_candidates.jsonl")]
    names = sys.argv[1:] or SHORTLIST
    with open("data/manifest_stage2.jsonl", "a") as mf:
        for name in names:
            rec = rec_for(name, rows)
            if not rec:
                print(f"{name:12} -> NOT FOUND in candidates"); continue
            out = dispatch(rec)
            mf.write(json.dumps(out) + "\n"); mf.flush()
            print(f"{name:12} -> {out.get('run_id','ERROR: '+out.get('error',''))}", flush=True)
