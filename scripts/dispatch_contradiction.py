"""Contradiction hunt: 20 Nodus agents comparing the supplement against the paper.

The paper is sealed. Any disagreement between it and the supplement is therefore
either a supplement error to correct before upload, or something the authors must
answer in rebuttal -- and it is far better to know which today.

Every lane receives the COMPLETE text of both documents. They differ only in the
claim domain each is asked to reconcile, because a lane that owns one domain
enumerates it, while a lane asked to "find contradictions" spot-checks.

Two corrections are already made in the supplement source and are NOT yet in the
rendered PDF the lanes are reading; they are listed in the prompt so no lane
spends its effort re-reporting them.

Harvest: python3 scripts/dispatch_contradiction.py --harvest
"""
import json, os, re, subprocess, sys

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex harness + kindle-alpha-api
REL = "output/aaai27-ready-to-submit"
MANIFEST = "data/manifest_contradiction.jsonl"


def pdftext(name):
    return subprocess.run(["pdftotext", f"{REL}/{name}", "-"],
                          capture_output=True, text=True).stdout


CONTEXT = """You are comparing two documents from one AAAI-27 submission: the
SEALED main paper, which cannot be changed, and the SUPPLEMENT, which is uploaded
today and still can be.

Your only question is whether they contradict each other. A contradiction is:
- the same quantity given two different values
- the same population described with two different denominators
- a method described one way in one and another way in the other
- a claim in one that the other's numbers do not support
- a term used with two different meanings

You are given the COMPLETE text of both. Work through YOUR domain exhaustively:
list every statement the paper makes about it, find the supplement's counterpart,
and reconcile them one by one. Report the pairs that do not reconcile, quoting
both sides.

Note what is NOT a contradiction, so you do not spend the lane on it:
- the paper naming a verdict Fail(cost-gap) while the artifact's data files carry
  the older string FAIL(regressed); the supplement states this equivalence
- the supplement giving more detail than the paper on the same point
- the paper stating a pooled figure and the supplement a per-configuration one,
  when they are consistent
- rounding, where both round the same underlying value

Two corrections are already applied to the supplement source but are not in the
rendered text you are reading. Do not report them:
1. a sentence claiming every scored task ships both a careful AND a naive
   reference; eight tasks ship only the careful one, and the text now says so
2. two verbatim blocks set below the permitted type size

Report only what you can quote from the payload."""

RULES = """
## Output -- print ONLY a JSON object, no prose, no fence:
{
  "lane": "<lane key>",
  "verdict": "CLEAN" | "CONCERN" | "BLOCKER",
  "findings": [
    {"severity": "blocker" | "concern" | "nit",
     "what": "one sentence naming the contradiction",
     "paper": "exact quote from the main paper",
     "supplement": "exact quote from the supplement",
     "why": "why these cannot both be true",
     "fix": "which side should change, given the paper is sealed"}
  ],
  "reconciled": "how many statements in your domain you checked, and that they agreed"
}
BLOCKER = a reviewer reading both would see the conflict. CONCERN = reconcilable
but confusing. Empty findings with verdict CLEAN is valid IF you enumerated the
whole domain."""

DOMAINS = {
    "d-pool": "The task pool: how many tasks are scored, how many candidates were "
        "excluded and why, how many control tasks exist, how many languages, what "
        "the admission criteria are and in what order they apply.",
    "d-grid": "The evaluation grid: the number of cells, configurations, models, "
        "effort tiers, attempts per cell, and the decomposition into efficient, "
        "cost-gap and incorrect. Check every denominator that derives from it.",
    "d-rot-rates": "Every rot rate stated anywhere: the per-model range, the pooled "
        "figure, the per-setting spread, the floor, and any per-task rate. Check "
        "that each is computed on the population it claims.",
    "d-effort": "The effort-tier analysis: how pairs are formed, which tier is the "
        "baseline, how many pairs, how many improve, how ties are handled, the "
        "p-value, and the model-level collapse.",
    "d-fcode": "The failure taxonomy: what F1 to F4 mean, how many trajectories "
        "carry each, how many reached the mechanism, how many connected it to cost, "
        "and what the re-examination changed.",
    "d-reliability": "The reliability of the coding: how many trajectories were "
        "double-coded, what was excluded and why, the agreement figures, the kappa, "
        "and which coding pass each figure is computed on.",
    "d-pcode": "The success-side coding: how many efficient trajectories were coded, "
        "what P1 to P4 mean, the share with no cost reasoning, the share that "
        "reasoned before writing, and how that relates to the efficient cell count.",
    "d-awareness": "The awareness frame: its size, what was excluded from it and "
        "why, the rot rates with and without a visible signal, the test used, and "
        "how its denominator relates to the scored grid.",
    "d-intervention": "The intervention: how many configurations and providers, how "
        "many pairs, the rot before and after, the efficient pass before and after, "
        "how many pairs improved and worsened, the test, and the correctness cost.",
    "d-regression": "The patch-level regression evidence: how many tasks have a "
        "counted path absent before the change, how many cost gaps that accounts "
        "for, how the remainder are checked, and what the result was.",
    "d-memorisation": "The memorisation checks: the closed-book probe, how many "
        "tasks it covers, how many are recallable, the rot on recallable versus "
        "clean tasks, the overlap audit, and the post-cutoff control set.",
    "d-oracles": "Oracle construction: how many decide on counts versus time, the "
        "calibration procedure, the reproducibility of the constants, the guard "
        "bands, and the validation criteria.",
    "d-construct": "Construct validity: the ratio the criterion requires, how it is "
        "measured, how many candidates fail it, what their ratios are, and what "
        "happens to them.",
    "d-network": "Network and contamination controls: outbound access, attempted "
        "fetches, the server-side search channel, how many records were audited, how "
        "many were exposed, and what happens to an exposed trial.",
    "d-models": "The models and scaffolds: how many models, how many providers, "
        "which scaffold each uses, which tiers each offers, and how the scaffold is "
        "held fixed.",
    "d-magnitude": "The size of the cost gaps: the median, the maximum, which tasks "
        "the ratio can be computed on, and what the ratio is relative to.",
    "d-metrics": "The metric definitions: pass, rot, the weighted solve score, the "
        "weights, and every formula. Check the supplement's formulas produce the "
        "paper's numbers.",
    "d-verdicts": "The verdict semantics: the three outcomes, what forces each, what "
        "a verifier error is, and how it is kept out of the scored population.",
    "d-terminology": "Terminology: is every term used with one meaning across both "
        "documents -- rot, cost gap, regression, budget, careful, naive, efficient, "
        "trial, cell, trajectory, configuration.",
    "d-deferrals": "Every point the paper defers to the supplement. Extract each, "
        "find what the supplement provides for it, and judge whether what is "
        "provided is what was promised.",
}


def lanes():
    main = pdftext("main-submitted.pdf")
    supp = pdftext("technical-supplement.pdf")
    return {k: (f"DOMAIN: {v}\n\n===== MAIN PAPER (complete)\n{main}"
                f"\n\n===== SUPPLEMENT (complete)\n{supp}")
            for k, v in DOMAINS.items()}


def dispatch(key, body):
    goal = f"{CONTEXT}\n\n# Your lane: **{key}**\n{body}\n{RULES}"
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You reconcile one claim domain across two documents. "
         "Your final message must be ONLY the JSON object -- no prose, no fence.",
         "--goal", goal],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"lane": key, "run_id": d.get("id") or d["run"]["id"],
                "goal_chars": len(goal)}
    except Exception:
        return {"lane": key, "error": (r.stdout + r.stderr)[-300:]}


def harvest():
    out, cost = {}, 0.0
    for rec in [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]:
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            continue
        cost += (d.get("usage") or {}).get("estimatedCostUsd", 0)
        m = re.search(r"\{.*\}", d.get("finalOutput") or "", re.S)
        if m:
            try:
                out[rec["lane"]] = json.loads(m.group())
            except Exception:
                out[rec["lane"]] = {"verdict": "UNPARSED",
                                    "raw": (d.get("finalOutput") or "")[:500]}
    json.dump(out, open("data/contradiction_results.json", "w"), indent=1)
    print(f"parsed {len(out)} lanes, ${cost:.2f}")
    return out


if __name__ == "__main__":
    if "--harvest" in sys.argv:
        harvest(); raise SystemExit
    L = lanes()
    only = [a for a in sys.argv[1:] if not a.startswith("--")] or list(L)
    with open(MANIFEST, "a") as mf:
        for k in only:
            rec = dispatch(k, L[k])
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{k:18} -> {rec.get('run_id', 'ERROR ' + str(rec.get('error'))[:70])}"
                  f"  ({rec.get('goal_chars', 0)//1000}k)", flush=True)
