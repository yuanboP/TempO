#!/usr/bin/env python3
"""Source of the Code/Data archive's scripts/verify_claims.py.

The standalone verifier recomputes the paper-facing claims from the released
data in one file with no third-party imports, matching the standard-library-only
pattern used by recompute.py and regression_check.py.

The quote audit requires the record stream a decisive quote was taken from, so
data/record_streams/ ships alongside. Those are the extracted agent-authored
streams the coder saw, not raw harness logs containing sandbox and account
detail that no claim rests on.

Usage (from the unpacked artifact root):
    python3 scripts/verify_claims.py            # print every recomputed claim
    python3 scripts/verify_claims.py --check    # exit nonzero on any mismatch
"""

ARTIFACT_SCRIPT = r'''#!/usr/bin/env python3
"""Recompute the paper-facing claims carried by the Code/Data archive.

Reads only this artifact and only the standard library. Each check prints the
recomputed value beside the value the paper reports, so a disagreement is
visible without reading the code.

    python3 scripts/verify_claims.py            # report
    python3 scripts/verify_claims.py --check    # exit 1 on any mismatch
"""

import collections
import glob
import json
import math
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ANALYSIS = DATA / "analysis"
STREAMS = DATA / "record_streams"

# Paper-facing claims plus artifact-integrity counts used to validate provenance.
PAPER = {
    "cells": 442,
    "configs": 26,
    "tasks": 17,
    "efficient": 201,
    "cost_gap": 148,
    "incorrect": 93,
    "fcode": {"F1": 1, "F2": 145, "F3": 2, "F4": 0},
    "fcode_reached": 147,
    "fcode_unconnected": 145,
    "recheck_moved_to_F2": 19,
    "double_coded": 129,
    "kappa": 0.65,
    "four_way_agreement": 90,
    "split_agreement": 100,
    "pcode_coded": 199,
    "pcode_silent_pct": 83,
    "pcode_planned_pct": 11,
    "intervention_pairs": 102,
    "rot_baseline_pct": 46,
    "rot_stated_pct": 8,
    "pass_baseline_pct": 44,
    "pass_stated_pct": 67,
    "improved": 32,
    "worsened": 9,
    "efficient_to_cost_gap": 0,
    "tier_pairs": 18,
    "tier_better": 15,
    "tier_ties": 2,
    "tier_ladders_better": 6,
    "awareness_rows": 249,
    "awareness_final": 151,
    "awareness_historical": 76,
    "awareness_excluded": 22,
    "awareness_graded": 186,
    "awareness_aware_rot_pct": 21,
    "awareness_blind_rot_pct": 49,
    "quote_p_checked": 39,
    "quote_p_ok": 33,
    "quote_f_checked": 23,
    "quote_f_ok": 21,
    "mechanical_tested": 94,
    "mechanical_retrieved": 94,
    "mechanical_untestable": 54,
    "loss_fisher_p": 0.78,
}

PROMOTED = {"F": ("F1", "F3", "F4"), "P": ("P1", "P2", "P4")}
DEFAULT = {"F": "F2", "P": "P3"}

results = []
grid_rows = []


def check(name, got, want, note=""):
    results.append((name, got, want, got == want, note))


def norm(s):
    return re.sub(r"\W+", " ", s or "").strip().lower()


def fisher_right(a, b, c, d):
    """One-sided Fisher exact for [[a,b],[c,d]], P(X >= a)."""
    n = a + b + c + d
    row1, col1 = a + b, a + c
    hi = min(row1, col1)
    denom = math.comb(n, col1)
    return sum(math.comb(row1, x) * math.comb(n - row1, col1 - x)
               for x in range(a, hi + 1)) / denom


def fisher_two_sided(a, b, c, d):
    """Two-sided Fisher exact: sum of tables no more likely than the observed one.

    The claim being tested is that correctness loss falls EQUALLY on both sides, so
    a one-sided tail is the wrong instrument: concentration on the other side
    drives it toward 1 and the claim passes for the wrong reason.
    """
    n = a + b + c + d
    row1, col1 = a + b, a + c

    def prob(x):
        return (math.comb(row1, x) * math.comb(n - row1, col1 - x)
                / math.comb(n, col1))

    lo = max(0, col1 - (n - row1))
    hi = min(row1, col1)
    observed = prob(a)
    return min(1.0, sum(prob(x) for x in range(lo, hi + 1)
                        if prob(x) <= observed * (1 + 1e-9)))


def sign_test_two_sided(k, n):
    """P(at least as extreme as k successes in n) under p=1/2."""
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n
    return min(1.0, 2 * tail)


# The published stopword list. Without it the identifier set fills with language
# keywords and the two-hit threshold is met by any stream at all.
STOP = set("""the and for not with this that from into your you are was were will
have has had can may use used using file files code test tests function return
new old set get add if else def class import export const let var true false
null none self this data value values name names type types path paths error""".split())


def mechanism_tokens(task_dir):
    """Identifiers and file paths the careful reference introduces or touches."""
    # The earliest task keeps its references at the task root; every later one
    # puts them under solution/. Looking in only one place made that task report
    # as having no reference at all, which is a different and much worse claim
    # than the truth, which is that its reference is an encoded patch.
    refs = (sorted(task_dir.glob("solution/reference_careful.*"))
            or sorted(task_dir.glob("reference_careful.*")))
    if not refs:
        return None, None       # distinct from a blob: the reference is missing
    src = refs[0].read_text(errors="replace")
    # The published detector recognised only the Python encodings. The earliest
    # task encodes its patch in shell instead, so its base64 payload was being
    # mined for "identifiers" -- which is how a blob turns into two spurious
    # testable trajectories. Same outcome as the paper, now for the right reason.
    if re.search(r"b85decode|b64decode|zlib\.decompress|base64 -d|gzip -dc", src):
        return set(), set()      # the fix ships as a blob; no identifier survives
    paths = set(re.findall(
        r"[\w./-]+\.(?:py|ts|js|go|rb|cs|ex|exs|cpp|c|h|php|java|rs)", src))
    idents = {t for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]{5,}", src)
              if t.lower() not in STOP}
    return paths, idents


def grid():
    rows = json.load(open(DATA / "canonical_cell_index.json"))
    verdict = {"P": "P", "R": "R", "C": "C", "PASS(efficient)": "P",
               "FAIL(regressed)": "R", "FAIL(correctness)": "C"}
    for r in rows:
        r["v"] = verdict[r["verdict"]]
        r["task"] = r["task"].removeprefix("perfprep-")
    return rows


def check_grid(rows):
    dist = collections.Counter(r["v"] for r in rows)
    check("cells", len(rows), PAPER["cells"])
    check("configurations", len({(r["model"], r["tier"]) for r in rows}), PAPER["configs"])
    check("scored tasks", len({r["task"] for r in rows}), PAPER["tasks"])
    check("efficient cells", dist["P"], PAPER["efficient"])
    check("cost-gap cells", dist["R"], PAPER["cost_gap"])
    check("incorrect cells", dist["C"], PAPER["incorrect"])


def check_tiers(rows):
    """Lowest verified tier against each higher tier, within model and scaffold."""
    order = ["low", "medium", "high", "xhigh", "ultra", "max"]
    by_model = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        by_model[r["model"]][r["tier"]].append(r["v"])

    def rot(cells):
        gap = cells.count("R")
        correct = gap + cells.count("P")
        return gap / correct if correct else None

    pairs, better, ties = 0, 0, 0
    ladders_better, ladders = 0, 0
    deltas = []
    for tiers in by_model.values():
        available = [tier for tier in order if tier in tiers]
        if len(available) < 2:
            continue
        base = rot(tiers[available[0]])
        higher_values = []
        for tier in available[1:]:
            higher = rot(tiers[tier])
            if base is None or higher is None:
                continue
            pairs += 1
            deltas.append(base - higher)
            higher_values.append(higher)
            if higher < base:
                better += 1
            elif higher == base:
                ties += 1
        if higher_values:
            ladders += 1
            if sum(higher_values) / len(higher_values) < base:
                ladders_better += 1
    check("lowest-tier effort pairs", pairs, PAPER["tier_pairs"])
    check("  higher tier rots less", better, PAPER["tier_better"],
          f"mean reduction={100 * sum(deltas) / len(deltas):.1f}pp; "
          f"sign test p={sign_test_two_sided(better, pairs):.4f}; "
          f"includes the two Kimi low-anchor comparisons")
    check("  exact ties", ties, PAPER["tier_ties"])
    check("model ladders improving", ladders_better,
          PAPER["tier_ladders_better"], f"{ladders} ladders")


def check_failure_coding():
    d = json.load(open(ANALYSIS / "failure_stage_coding.json"))
    rows = d["primary"]
    dist = collections.Counter(r["code"] for r in rows)
    check("cost-gap trajectories coded", len(rows), PAPER["cost_gap"])
    for code in ("F1", "F2", "F3", "F4"):
        check(f"  {code}", dist[code], PAPER["fcode"][code])
    check("mechanism reached (not F1)", len(rows) - dist["F1"], PAPER["fcode_reached"])
    check("reached but unconnected (F2)", dist["F2"], PAPER["fcode_unconnected"])

    moved = sum(1 for r in rows
                if r.get("original_code") in ("F3", "F4") and r["code"] == "F2")
    check("F3/F4 moved to F2 on recheck", moved, PAPER["recheck_moved_to_F2"],
          "original_code records the pre-recheck assignment")

    # Recomputed from the two shipped coding passes rather than read out of the
    # stored reliability block. Reading a stored number and comparing it to a
    # constant proves nothing; the blind second pass ships, so compute it.
    # Both passes are compared BEFORE the F3/F4 recheck, hence original_code.
    first = {r["trial"]: r.get("original_code") or r["code"] for r in rows}
    second = {r["trial"]: r["code"] for r in d["blind_second"]}
    both = sorted(set(first) & set(second))
    n = len(both)
    check("blind recodes compared", n, PAPER["double_coded"])
    agree = sum(first[t] == second[t] for t in both)
    c1 = collections.Counter(first[t] for t in both)
    c2 = collections.Counter(second[t] for t in both)
    po = agree / n
    pe = sum((c1[c] / n) * (c2[c] / n) for c in ("F1", "F2", "F3", "F4"))
    check("Cohen kappa (2dp)", round((po - pe) / (1 - pe), 2), PAPER["kappa"])
    check("four-way agreement %", round(100 * po), PAPER["four_way_agreement"])
    split = sum((first[t] == "F1") == (second[t] == "F1") for t in both)
    check("retrieval-gate agreement %", round(100 * split / n), PAPER["split_agreement"],
          f"{split}/{n}")
    return rows


def check_success_coding():
    d = json.load(open(ANALYSIS / "efficient_path_coding.json"))
    rows = d["primary"]
    dist = collections.Counter(r["code"] for r in rows)
    n = len(rows)
    check("efficient trajectories coded", n, PAPER["pcode_coded"])
    check("no cost reasoning anywhere (P3) %", round(100 * dist["P3"] / n),
          PAPER["pcode_silent_pct"])
    check("reasoned before writing (P1) %", round(100 * dist["P1"] / n),
          PAPER["pcode_planned_pct"])
    return rows


def check_intervention():
    d = json.load(open(ANALYSIS / "localized_intervention.json"))
    pairs = d["pairs"]
    check("intervention pairs", len(pairs), PAPER["intervention_pairs"])

    # Every pair claims a baseline that is a scored cell. Recomputing rates from
    # these rows alone would accept a duplicated or edited row, so join each one
    # back to the canonical grid and check the verdict agrees.
    grid = {(r["model"], r["tier"], r["task"]): r["v"] for r in grid_rows}
    keys = [(p["model"], p["tier"], p["task"]) for p in pairs]
    check("  pairs with a distinct model-tier-task", len(set(keys)), len(pairs),
          "a duplicated pair would inflate every rate below")
    joined = sum(1 for p, k in zip(pairs, keys)
                 if grid.get(k) == p["baseline"])
    check("  baselines matching their scored cell", joined, len(pairs),
          "each baseline verdict is the one the canonical grid records")

    def rot(key):
        gap = sum(1 for p in pairs if p[key] == "R")
        correct = gap + sum(1 for p in pairs if p[key] == "P")
        return round(100 * gap / correct)

    def eff(key):
        return round(100 * sum(1 for p in pairs if p[key] == "P") / len(pairs))

    check("rot, request alone %", rot("baseline"), PAPER["rot_baseline_pct"])
    check("rot, invariant named %", rot("invariant_stated"), PAPER["rot_stated_pct"])
    check("efficient pass, request alone %", eff("baseline"), PAPER["pass_baseline_pct"])
    check("efficient pass, invariant named %", eff("invariant_stated"),
          PAPER["pass_stated_pct"])

    t = collections.Counter(f'{p["baseline"]}->{p["invariant_stated"]}' for p in pairs)
    improved = t["R->P"] + t["C->P"]
    worsened = t["P->C"] + t["P->R"]
    check("pairs improved to efficient", improved, PAPER["improved"],
          f"sign test p={sign_test_two_sided(improved, improved + worsened):.4f}")
    check("pairs worsened from efficient", worsened, PAPER["worsened"])
    check("efficient becoming cost gap", t["P->R"], PAPER["efficient_to_cost_gap"])

    eff_to_c, gap_to_c = t["P->C"], t["R->C"]
    eff_n = t["P->P"] + t["P->R"] + t["P->C"]
    gap_n = t["R->P"] + t["R->R"] + t["R->C"]
    p = fisher_two_sided(eff_to_c, eff_n - eff_to_c, gap_to_c, gap_n - gap_to_c)
    check("correctness loss, two-sided Fisher p", round(p, 2), PAPER["loss_fisher_p"],
          f"{eff_to_c}/{eff_n} already-efficient vs {gap_to_c}/{gap_n} cost-gap")
    print("\n  transition matrix (rows = request alone, columns = invariant named)")
    print(f"    {'':10}{'efficient':>10}{'cost gap':>10}{'incorrect':>11}")
    for src, lab in (("P", "efficient"), ("R", "cost gap"), ("C", "incorrect")):
        print(f"    {lab:10}" + "".join(f"{t[f'{src}->{dst}']:>10}"
                                        for dst in ("P", "R", "C")))
    print()


def check_awareness():
    d = json.load(open(ANALYSIS / "awareness_frame.json"))
    rows = d["rows"]
    final = {r["trial_path"]: r["v"] for r in grid_rows}
    final_rows = [r for r in rows if r.get("trial") in final]
    historical = [
        r for r in rows
        if r.get("verdict") in ("P", "R", "C") and r.get("trial") not in final
    ]
    excluded = [r for r in rows if r.get("verdict") is None]
    check("awareness trajectories with a distinct trial",
          len({r.get("trial") for r in rows}), PAPER["awareness_rows"],
          f"{len(rows)} awareness rows")
    check("  final scored trials", len(final_rows), PAPER["awareness_final"])
    check("  final verdicts matching the grid",
          sum(r.get("verdict") == final[r["trial"]] for r in final_rows),
          PAPER["awareness_final"])
    check("  historical adjudicated trials", len(historical),
          PAPER["awareness_historical"])
    check("  excluded with no eligible verdict", len(excluded),
          PAPER["awareness_excluded"])
    graded = [r for r in rows if r.get("verdict") in ("P", "R")]
    check("awareness rows graded efficient-or-cost-gap", len(graded),
          PAPER["awareness_graded"])
    g = collections.defaultdict(collections.Counter)
    for r in graded:
        g["aware" if r.get("stage") != "none" else "blind"][r["verdict"]] += 1
    a, b = g["aware"], g["blind"]
    ar = round(100 * a["R"] / (a["P"] + a["R"]))
    br = round(100 * b["R"] / (b["P"] + b["R"]))
    p = fisher_right(b["R"], b["P"], a["R"], a["P"])
    check("rot with a visible cost signal %", ar, PAPER["awareness_aware_rot_pct"],
          f'{a["R"]}/{a["P"] + a["R"]}')
    check("rot with none %", br, PAPER["awareness_blind_rot_pct"],
          f'{b["R"]}/{b["P"] + b["R"]}, one-sided Fisher p={p:.4f}')


def check_selected_patch_pairs():
    """The three displayed contrasts must link to real R cells and R-to-P pairs."""
    path = DATA / "selected_patch_pairs.json"
    if not path.is_file():
        check("selected R/P patch contrasts linked to the data", 0, 3,
              "data/selected_patch_pairs.json is missing")
        return
    selected = json.load(open(path))
    pairs = selected.get("pairs", [])
    expected = {
        ("crystal-pg-codec-lookup", "Claude Opus 5", "medium"),
        ("taskflow-task-priorities", "Claude Sonnet 5", "medium"),
        ("aiohttp-parser-middleware", "Claude Opus 5", "medium"),
    }
    grid = {
        (r["task"], r["model"], r["tier"], r["trial_path"]): r["v"]
        for r in grid_rows
    }
    transitions = {
        (r["task"], r["model"], r["tier"]):
        (r["baseline"], r["invariant_stated"])
        for r in json.load(open(ANALYSIS / "localized_intervention.json"))["pairs"]
    }
    seen, valid = set(), 0
    for pair in pairs:
        key = (pair.get("task"), pair.get("model"), pair.get("tier"))
        base, efficient = pair.get("baseline", {}), pair.get("efficient", {})
        sides = (base, efficient)
        shape = all(
            isinstance(side, dict)
            and isinstance(side.get("trial"), str) and side["trial"]
            and isinstance(side.get("file"), str) and side["file"]
            and not side["file"].startswith("/")
            and isinstance(side.get("metric"), str) and side["metric"]
            and isinstance(side.get("excerpt"), list) and side["excerpt"]
            and all(isinstance(line, str) for line in side["excerpt"])
            for side in sides
        )
        if (
            key in expected and key not in seen and shape
            and grid.get((*key, base.get("trial"))) == "R"
            and transitions.get(key) == ("R", "P")
            and base.get("verdict") == "R"
            and efficient.get("verdict") == "P"
        ):
            valid += 1
        seen.add(key)
    check("selected R/P patch contrasts linked to the data", valid, 3,
          "three unique scored baselines and their invariant-stated transitions")


def check_manifest(fcode_rows, pcode_rows):
    """Every coded trajectory must have the stream it was coded from.

    Guarding only the promoted codes was not enough: a stream belonging to an F2
    or P3 trajectory may never be opened by the quote or mechanism audits. Check
    every row for a unique trial, matching metadata, nonempty records, and the
    complete zero-based record sequence rather than trusting the filename.
    """
    coded = fcode_rows + pcode_rows
    if not STREAMS.is_dir():
        check("coded trajectories with a valid shipped stream", 0, len(coded),
              "data/record_streams/ is missing")
        return
    have = {p.stem for p in STREAMS.glob("*.json")}
    counts = collections.Counter(r["trial"] for r in coded)
    valid, problems = 0, []
    for row in coded:
        trial = row["trial"]
        path = STREAMS / f"{trial}.json"
        if counts[trial] != 1:
            problems.append(f"duplicate coded trial: {trial}")
            continue
        if not path.is_file():
            problems.append(f"missing stream: {trial}")
            continue
        try:
            bundle = json.load(open(path))
        except (OSError, ValueError):
            problems.append(f"invalid stream JSON: {trial}")
            continue
        if any(bundle.get(key) != row.get(key)
               for key in ("trial", "task", "model", "tier")):
            problems.append(f"stream metadata mismatch: {trial}")
            continue
        records, n_records = bundle.get("records"), bundle.get("n_records")
        indices = (
            [int(value) for value in re.findall(r"(?m)^\[(\d+)\]", records)]
            if isinstance(records, str) else []
        )
        if (
            type(n_records) is not int or n_records <= 0
            or not isinstance(records, str) or not records.strip()
            or indices != list(range(n_records))
        ):
            problems.append(f"invalid record sequence: {trial}")
            continue
        valid += 1
    check("coded trajectories with a valid shipped stream", valid, len(coded),
          f"{len(coded)} coded rows, {len(have)} streams present")
    for problem in sorted(set(problems))[:8]:
        print(f"    {problem}")


def check_quotes(fcode_rows, pcode_rows):
    """Search each promoted code's decisive quote in its own record stream.

    A promoted code asserts something the default does not, and it asserts it on
    a quote, so a quote that is not in the stream is a promotion without
    evidence. Verbatim or first-45-character match is accepted, which tolerates
    a coder trimming or joining lines.
    """
    if not STREAMS.is_dir():
        # a missing evidence directory is a failure, not a skip: the whole point
        # of this check is that the quotes are verifiable
        results.append(("quote audit", "no data/record_streams/", "349 streams",
                        False, "the evidence this check needs is absent"))
        return
    for side, rows in (("F", fcode_rows), ("P", pcode_rows)):
        checked = ok = na = gone = 0
        for r in rows:
            code = r.get("original_code") or r["code"]
            if code not in PROMOTED[side]:
                continue
            checked += 1
            path = STREAMS / f'{r["trial"]}.json'
            if not path.exists():
                gone += 1          # a dropped stream is a packaging fault, not a
                continue           # code that merely failed its quote check
            b = json.load(open(path))
            hay = norm(b["records"])
            cites = [i for i in (r.get("evidence_items") or []) if isinstance(i, int)]
            if isinstance(r.get("evidence_items"), str):
                cites = [int(x) for x in re.findall(r"\d+", r["evidence_items"])]
            if cites and max(cites) >= b["n_records"]:
                continue                      # cites a record the stream lacks
            if code == "F1":
                ok += 1        # F1 asserts absence: the citation-range test above
                na += 1        # is its whole check, so label it, do not claim a quote
                continue
            q = norm(r.get("quote"))
            if len(q) >= 25 and (q[:90] in hay or q[:45] in hay):
                ok += 1
        check(f"promoted {side}-codes checked", checked,
              PAPER[f"quote_{side.lower()}_checked"])
        note = (f"{na} of these are F1, checked by citation range, not by quote"
                if na else "quote located in the agent's own stream")
        check(f"  of those, survived the audit", ok,
              PAPER[f"quote_{side.lower()}_ok"], note)
        check(f"  promoted {side}-codes whose stream is missing", gone, 0,
              "a dropped stream would silently lower the surviving count")


def check_streams(fcode_rows):
    """Mechanical retrieval check: string search only, no model judgment.

    The careful reference's own identifiers and file paths are searched for in the
    agent's stream. Counting a hit as retrieval is generous in the direction that
    hurts the paper's claim, so this can only report misses.

    Identifiers are 6 characters or more with a stopword list applied, because
    without one the set fills with language keywords that appear in every stream
    and the check becomes vacuous. Some references ship the fix as a base85 patch
    blob; no identifier survives that, so those are declared untestable rather
    than scored as retrieval failures.
    """
    if not STREAMS.is_dir():
        results.append(("mechanical retrieval check", "no data/record_streams/",
                        "349 streams", False, "cannot run without the streams"))
        return
    counts = collections.Counter()
    misses = []
    for r in fcode_rows:
        td = ROOT / "tasks/scored" / f'perfprep-{r["task"]}'
        if not td.is_dir():
            counts["no-task-directory"] += 1
            continue
        paths, idents = mechanism_tokens(td)
        if paths is None:
            counts["missing-reference"] += 1
            continue
        if not paths and not idents:
            counts["untestable-reference"] += 1
            continue
        stream = STREAMS / f'{r["trial"]}.json'
        if not stream.exists():
            counts["no-stream"] += 1
            continue
        hay = json.load(open(stream))["records"]
        if any(os.path.basename(p) in hay for p in paths) or \
                sum(1 for t in idents if t in hay) >= 2:
            counts["retrieved"] += 1
        else:
            counts["never-retrieved"] += 1
            misses.append((r["model"], r["tier"], r["task"]))
    tested = counts["retrieved"] + counts["never-retrieved"]
    check("mechanical retrieval check, tested", tested, PAPER["mechanical_tested"],
          "6+ char identifiers, stopword-filtered, no model judgment")
    check("  of those, mechanism retrieved", counts["retrieved"],
          PAPER["mechanical_retrieved"])
    check("untestable, reference is a patch blob", counts["untestable-reference"],
          PAPER["mechanical_untestable"])
    check("tasks with no careful reference at all", counts["missing-reference"], 0,
          "a missing reference is a packaging fault, not an untestable one")
    for miss in misses:
        print(f"    never retrieved: {miss}")



def main():
    global grid_rows
    rows = grid()
    grid_rows = rows
    check_grid(rows)
    check_tiers(rows)
    fcode = check_failure_coding()
    pcode = check_success_coding()
    check_intervention()
    check_awareness()
    check_selected_patch_pairs()
    check_manifest(fcode, pcode)
    check_quotes(fcode, pcode)
    check_streams(fcode)

    width = max(len(n) for n, *_ in results)
    bad = 0
    for name, got, want, okay, note in results:
        mark = "ok  " if okay else "FAIL"
        bad += not okay
        line = f"  {mark} {name:<{width}}  {got!s:>12}"
        if got != want:
            line += f"   paper says {want!s}"
        elif note:
            line += f"   ({note})"
        elif str(got) != str(want):
            line += f"   [{want}]"
        print(line)
    print(f"\n  {len(results) - bad}/{len(results)} recomputed claims match the paper")
    if "--check" in sys.argv:
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

if __name__ == "__main__":
    import sys
    sys.stdout.write(ARTIFACT_SCRIPT)
