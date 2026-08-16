"""Reviewer simulation: 20 Nodus agents reading only the two PDFs.

Every earlier round handed the agents source, data and scripts, which is more
than a reviewer gets. A reviewer has the sealed paper and the supplement, and
nothing else. Anything they cannot check from those two documents becomes a
question, and questions are what the author has to answer in October.

So each lane here reads exactly what a reviewer reads, takes one reviewing
stance, and produces both objections and the questions it would put to the
authors. No lane is given the artifact, so "the data is in the ZIP" is not
available as an answer -- which is the point.

Harvest: python3 scripts/dispatch_reviewer.py --harvest
"""
import json, re, subprocess, sys

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex harness + kindle-alpha-api
REL = "output/aaai27-ready-to-submit"
MANIFEST = "data/manifest_reviewer.jsonl"


def pdftext(name):
    return subprocess.run(["pdftotext", f"{REL}/{name}", "-"],
                          capture_output=True, text=True).stdout


CONTEXT = """You are reviewing a submission to AAAI-27. You have two documents and
nothing else: the main paper and its supplementary material. You do not have the
code, the data, or the authors.

The paper claims that coding agents, given a feature request that never mentions
performance, produce functionally correct patches that violate a cost constraint
the surrounding repository already encodes. It introduces a 17-task benchmark
mined from real merged upstream changes, reports that 23-51% of functionally
correct solutions exceed an upstream-calibrated budget, audits agent trajectories
to locate where the constraint is lost, and shows that appending one sentence
naming the invariant cuts the rate from 46% to 8%.

Review it the way a careful, sceptical, fair reviewer would. That means:
- an objection must be something you can point at in the text, not a general
  worry about the topic
- if a claim is supported, say so; padding a review with weak objections wastes
  everyone's time and you will be scored on precision, not volume
- where you cannot verify something from these two documents, that is a QUESTION
  for the authors, not automatically a flaw -- but say what answer would satisfy
  you
- the authors cannot change the main paper, so distinguish what is fixable in the
  supplement from what can only be answered in rebuttal

Work your assigned stance exhaustively before reporting."""

RULES = """
## Output -- print ONLY a JSON object, no prose, no fence:
{
  "lane": "<lane key>",
  "recommendation": "accept" | "weak accept" | "borderline" | "weak reject" | "reject",
  "objections": [
    {"severity": "major" | "minor",
     "what": "one sentence",
     "quote": "the exact sentence from the paper or supplement you are objecting to",
     "where": "paper" | "supplement",
     "why": "why it does not hold, or what it fails to establish",
     "fixable_in_supplement": true | false}
  ],
  "questions": [
    {"question": "what you would ask the authors",
     "why_it_matters": "what your assessment turns on",
     "satisfying_answer": "the answer that would resolve it"}
  ],
  "strengths": ["what genuinely holds up, briefly"],
  "checked": "one sentence on what you worked through"
}
An empty objections list with a positive recommendation is a valid result."""

STANCES = {
    "r-construct": "Stance: does the benchmark measure what it claims? Interrogate "
        "the chain from 'upstream engineers preserved a mechanism' to 'the agent "
        "regressed performance'. Where could a correct-but-over-budget verdict mean "
        "something other than what the authors say it means?",
    "r-selection": "Stance: the scored set is admitted partly on the condition that "
        "some evaluated model failed it. Work out exactly what that does to every "
        "headline rate, and whether the paper's framing of it is honest and "
        "sufficient.",
    "r-statistics": "Stance: check every statistical claim. The tests, the "
        "denominators, the handling of ties, one- versus two-sided, multiplicity "
        "across many comparisons, and whether any p-value is doing work its design "
        "cannot support.",
    "r-causality": "Stance: separate association from manipulation. Which findings "
        "are observational, which are interventions, and does the writing ever let "
        "an observed association read as a mechanism?",
    "r-external": "Stance: external validity. Seventeen tasks, seven languages, one "
        "mining pipeline, one harness family. What does the paper's evidence license "
        "us to conclude beyond this set, and does it claim more?",
    "r-oracle": "Stance: the oracle decides everything. Could a patch pass or fail "
        "for reasons unrelated to the constraint? Consider thresholds, workloads, "
        "guard bands, timing versus counting, and implementations the oracle would "
        "misjudge.",
    "r-llm-coding": "Stance: the mechanism findings rest on codes assigned by a "
        "language model. What does that buy and what does it cost? Judge the "
        "reliability evidence, the audits, and whether the conclusions would survive "
        "if the coding were wrong.",
    "r-intervention": "Stance: the intervention is the paper's strongest claim. Is "
        "it a fair test? Consider what the added sentence supplies, what else it "
        "changes, whether the comparison is matched, and what the correctness cost "
        "means.",
    "r-fairness": "Stance: cross-system comparison. Different providers, different "
        "scaffolds, different effort vocabularies, one attempt per cell. Is any "
        "comparison in the paper unfair, and does the paper say so where it is?",
    "r-reproducibility": "Stance: could you rerun this? Judge only what the two "
        "documents tell you: environments, pinning, seeds, sampling, versions, "
        "costs, and what is promised versus specified.",
    "r-tables": "Stance: read every table against the text that cites it. Do the "
        "numbers in the tables support the sentences that reference them, and does "
        "any table contradict another?",
    "r-figures": "Stance: read every figure caption against what the figure is said "
        "to show and against the numbers elsewhere. Does any caption claim more than "
        "the figure can establish?",
    "r-writing": "Stance: clarity. Undefined terms, terms used two ways, forward "
        "references that do not resolve, sentences whose grammar says something other "
        "than the numbers do.",
    "r-limitations": "Stance: what is missing from the paper's own account of its "
        "limitations? Name the objections a reader will have that the paper never "
        "raises.",
    "r-related": "Stance: positioning. Given what the paper says about neighbouring "
        "benchmarks, is the claimed distinguishing conjunction real, and is any "
        "neighbour's contribution understated?",
    "r-overclaim": "Stance: hunt overclaiming. Go sentence by sentence through the "
        "abstract, introduction, results and discussion, and flag every claim that is "
        "stronger than the evidence offered for it.",
    "r-contradiction": "Stance: internal consistency. Find every place the paper and "
        "the supplement disagree, or where either disagrees with itself, quoting both "
        "sides.",
    "r-supplement-value": "Stance: judge the supplement on its own terms. Does it "
        "contain what the paper says it does, is any of it redundant with the paper, "
        "and is anything a reviewer would need still missing?",
    "r-rebuttal": "Stance: you are writing the questions the authors must answer in "
        "rebuttal. Produce the ones whose answers would actually change your score, "
        "ordered by how much.",
    "r-accept-reject": "Stance: the deciding vote. Weigh contribution against "
        "weakness and state what would move you one notch in each direction. Be "
        "concrete about the single change that would most improve the paper.",
}


def lanes():
    main = pdftext("main-submitted.pdf")
    supp = pdftext("technical-supplement.pdf")
    both = (f"===== MAIN PAPER (complete)\n{main}"
            f"\n\n===== SUPPLEMENTARY MATERIAL (complete)\n{supp}")
    return {k: f"{v}\n\n{both}" for k, v in STANCES.items()}


def dispatch(key, body):
    goal = f"{CONTEXT}\n\n# Your stance: **{key}**\n{body}\n{RULES}"
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a careful, sceptical, fair AAAI reviewer. Your "
         "final message must be ONLY the JSON object -- no prose, no fence.",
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
                out[rec["lane"]] = {"recommendation": "UNPARSED",
                                    "raw": (d.get("finalOutput") or "")[:500]}
    json.dump(out, open("data/reviewer_results.json", "w"), indent=1)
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
            print(f"{k:20} -> {rec.get('run_id', 'ERROR ' + str(rec.get('error'))[:70])}"
                  f"  ({rec.get('goal_chars', 0)//1000}k)", flush=True)
