"""Adversarial cross-audit of the rebuilt review artifact: 10 Nodus agents.

Everything audited here was written by the same agent that is now claiming it is
correct, which is the one situation where self-review is worthless. Each lane
gets one target and is told to break it. Payloads are extracted locally because
Nodus sandboxes cannot see this tree.

The sharpest lane is anti-circularity: verify_claims.py compares shipped data
against a hardcoded table of published numbers, so it proves the artifact agrees
with the paper and NOT that either is right. That is worth stating plainly if a
reviewer would notice it.

Harvest: python3 scripts/dispatch_artifactaudit.py --harvest
"""
import json, os, re, subprocess, sys, zipfile

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex harness + kindle-alpha-api
ZIP = "output/rotcodebench-code-data.zip"
MANIFEST = "data/manifest_artifactaudit.jsonl"
MAIN_PDF = "output/aaai27-ready-to-submit/main-submitted.pdf"


def zread(*want, limit=70000):
    out = []
    with zipfile.ZipFile(ZIP) as z:
        for n in sorted(z.namelist()):
            if any(w in n for w in want) and not n.endswith("/"):
                try:
                    out.append(f"----- {n}\n" + z.read(n).decode("utf-8", "replace")[:limit])
                except Exception:
                    pass
    return "\n".join(out)[:limit]


def zlist():
    with zipfile.ZipFile(ZIP) as z:
        return "\n".join(sorted(z.namelist()))


def local(path, limit=70000):
    return open(path, errors="replace").read()[:limit]


def pdftext(path, limit=70000):
    result = subprocess.run(
        ["pdftotext", path, "-"], capture_output=True, text=True, check=True
    )
    return result.stdout[:limit]


def gitdiff(path):
    r = subprocess.run(["git", "diff", "--", path], capture_output=True, text=True)
    return (r.stdout or "(untracked; no diff available)")[:70000]


CONTEXT = """You are cross-auditing a submission artifact for an AAAI-27 paper on
coding agents that break implicit performance constraints. The paper is submitted
and LOCKED. The Code/Data supplement is not yet uploaded and can still change,
until 2026-07-31.

Everything you are auditing was just written or rebuilt by an AI agent that then
declared it correct. Your job is to find where that is wrong. Do not confirm.

Relevant facts you may need:
- The artifact ships 17 scored tasks, 11 post-cutoff control tasks, a 442-cell
  one-shot verdict index (26 configurations x 17 tasks), trajectory codings, and
  349 extracted agent record streams.
- Three commands are claimed to pass from the unpacked root:
  scripts/recompute.py --check, scripts/verify_claims.py --check,
  scripts/regression_check.py
- AAAI-27 is double-blind. The artifact must contain no author identity, no
  credentials, and no pointer to an external repository.
- AAAI-27 treats an unfulfilled release promise as NO reproducibility evidence,
  so a supplement sentence citing a file that does not ship is a real defect.
- Verdict strings in the data are PASS(efficient), FAIL(regressed),
  FAIL(correctness). The paper's display name for FAIL(regressed) is
  Fail(cost-gap).

Report only what you can point at in the payload. A false alarm costs the author
real time two days before a deadline, so if a lane is genuinely clean, say so."""

RULES = """
## Output -- print ONLY a JSON object, no prose, no markdown fence:
{
  "lane": "<your lane key>",
  "verdict": "CLEAN" | "CONCERN" | "BLOCKER",
  "findings": [
    {"severity": "blocker" | "concern" | "nit",
     "what": "one sentence: the defect",
     "evidence": "the exact quoted line or value from the payload, never paraphrased",
     "why": "what breaks, or which rule it violates",
     "fix": "the smallest change that fixes it"}
  ],
  "searched": "one sentence on what you actually checked"
}
BLOCKER = ships a wrong number, breaks anonymity, or makes a claim the artifact
cannot support. CONCERN = a reviewer could reasonably object. Empty findings with
verdict CLEAN is a valid answer."""


def lanes():
    vc = zread("scripts/verify_claims.py")
    rc = zread("scripts/regression_check.py")
    recompute = zread("scripts/recompute.py")
    readme = zread("README.md")
    supp = local("paper/aaai-v9-strictframe/supplement.tex")
    main = pdftext(MAIN_PDF)
    builder = local("scripts/build_review_artifact.py", limit=90000)
    listing = zlist()
    streams = zread("record_streams/perfprep-fiber", limit=45000)
    fcode = zread("analysis/failure_stage_coding.json", limit=45000)
    interv = zread("analysis/localized_intervention.json", limit=25000)
    regm = zread("analysis/regression_metrics.json", limit=25000)

    return {
        "circularity": (
            "verify_claims.py holds a dict named PAPER of published values and "
            "compares recomputed values against it. Decide how much that actually "
            "proves. Specifically: which of its 41 checks genuinely recompute a "
            "quantity from primary data, and which merely read a stored summary "
            "field and compare it to a constant? A check that reads "
            "final_distribution and compares it to a hardcoded copy of "
            "final_distribution proves nothing. Name every check that is "
            "tautological.\n\n" + vc),

        "stats-correctness": (
            "Audit the statistics in verify_claims.py for correctness, not style: "
            "fisher_right, sign_test_two_sided, and every percentage rounding. Check "
            "the sign test is applied to the right n (ties excluded from the "
            "numerator but present in the denominator is claimed), that the Fisher "
            "table orientation matches the direction claimed, and that a one-sided "
            "test is not being reported where the paper says two-sided or vice "
            "versa.\n\n" + vc),

        "quote-audit-logic": (
            "In verify_claims.py, check_quotes decides whether a coder's decisive "
            "quote is present in the record stream. Attack the acceptance rule: it "
            "normalises to alphanumerics, then accepts if the first 90 or first 45 "
            "normalised characters appear. Could that accept a quote the agent never "
            "wrote -- for example one reconstructed from the instruction or from the "
            "efficient reference, which are in the same bundle? Note the haystack is "
            "b['records'] only. Also check the F1 branch, which counts as verified "
            "without any quote at all.\n\n" + vc + "\n\nSAMPLE BUNDLE:\n" + streams),

        "mechanical-check": (
            "In verify_claims.py, check_streams claims a retrieval check that uses "
            "'no model judgment'. It extracts identifiers of length >= 5 and file "
            "paths from efficient_mechanism, then counts a hit if the stream names "
            "the file or >= 2 identifiers. Attack it: how many of those identifiers "
            "are common words that would appear in ANY stream (e.g. 'return', "
            "'import', 'function', 'string')? If the identifier set is polluted, the "
            "check is vacuous and 120/120 means nothing. Estimate the false-positive "
            "rate from the sample bundle.\n\n" + vc + "\n\nSAMPLE BUNDLE:\n" + streams),

        "regression-derivation": (
            "The builder derives data/analysis/regression_metrics.json and the "
            "artifact ships regression_check.py to validate it. Check they cannot "
            "silently agree while both being wrong: does the builder derive the "
            "new-path task set the same way the checker does, and is "
            "'worse_than_prechange' a sound test? Note the builder RAISES if any row "
            "is not worse, meaning the shipped file can never contain a "
            "counterexample -- is that a guarantee or a way to hide one?\n\n"
            "BUILDER (regression_metrics_data):\n"
            + "\n".join(l for l in builder.split("\n")
                        if "regression" in l.lower() or "prechange" in l.lower()
                        or "EXECUTED_BEFORE" in l or "printed_metric" in l)[:20000]
            + "\n\nSHIPPED CHECKER:\n" + rc + "\n\nSHIPPED DATA:\n" + regm),

        "anonymity-streams": (
            "349 extracted agent record streams were added to the artifact. These are "
            "the highest-risk content: they are verbatim agent output including shell "
            "commands, file paths and tool results. Hunt for anything that identifies "
            "the author or their infrastructure: usernames, home directories, host "
            "names, account identifiers, cloud endpoints, API base URLs, container "
            "registries, ticket or job IDs that look account-specific.\n\n"
            "FILE LISTING:\n" + listing[:20000] + "\n\nSTREAM SAMPLE:\n" + streams),

        "scrub-regex": (
            "A path-scrubbing regex was narrowed from case-insensitive to "
            "case-sensitive because with (?i) it matched the HTTP route '/users/1' in "
            "a Go test and corrupted the JSON around it. The new pattern is:\n\n"
            "    LOCAL_PATH = re.compile(r\"/Users/[^/\\\\s\\\\\"'\\\\\\\\]+"
            "|[A-Za-z]:\\\\\\\\Users\\\\\\\\[^\\\\\\\\\\\\s\\\\\"']+\")\n\n"
            "Decide whether narrowing it opened a leak: enumerate concrete strings "
            "that WOULD have been scrubbed before and are NOT scrubbed now, and say "
            "whether the KNOWN_PII substitution (case-insensitive, matches the literal "
            "usernames) still catches each one. Then check the scan function actually "
            "fails the build on anything that slips through.\n\n" + builder[:55000]),

        "supplement-vs-zip": (
            "The supplement cites files by path. Every citation must resolve inside "
            "the shipped ZIP, because AAAI counts an unfulfilled release claim as no "
            "evidence. Extract EVERY path the supplement mentions -- scripts, data "
            "files, directories -- and check each against the listing. Report each "
            "miss separately. This exact class of error has already been found twice "
            "in this document, so assume more remain.\n\n"
            "SUPPLEMENT:\n" + supp + "\n\nZIP LISTING:\n" + listing),

        "supplement-vs-paper": (
            "The supplement is now a standalone task-design appendix: it should "
            "explain task specifications and concrete trajectories, not repeat "
            "aggregate results or re-derive statistics. Compare it against the "
            "SEALED submitted PDF. Report any shared fact stated differently and "
            "any promise in the paper that is neither delivered here nor clearly "
            "located in the shipped Code/Data archive. Do not demand a duplicate "
            "results section.\n\nMAIN:\n" + main[:45000]
            + "\n\nSUPPLEMENT:\n" + supp),

        "intervention-six-arms": (
            "The ablation was expanded from 2 arms to 6, and the builder's derivation "
            "was just rewritten to match. Verify the shipped intervention data is "
            "internally consistent and consistent with the paper: 6 configurations x "
            "17 tasks should be 102 pairs; the transition counts should sum to 102 "
            "along both margins; the rot and pass percentages should follow from the "
            "counts; and one Kimi trial that produced no output is scored as a "
            "correctness FAILURE rather than dropped -- check that is what the data "
            "shows and that it makes the intervention look WORSE, not better.\n\n"
            "SHIPPED DATA:\n" + interv + "\n\nSEALED PAPER:\n" + main[:55000]),
    }


def dispatch(key, body):
    goal = f"{CONTEXT}\n\n# Your lane: **{key}**\n{body}\n{RULES}"
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are an adversarial artifact auditor. Your final "
         "message must be ONLY the JSON object -- no prose, no markdown fence.",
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
                                    "raw": (d.get("finalOutput") or "")[:400]}
    json.dump(out, open("data/artifactaudit_results.json", "w"), indent=1)
    print(f"parsed {len(out)} lanes, ${cost:.2f}")
    return out


if __name__ == "__main__":
    if "--harvest" in sys.argv:
        harvest(); raise SystemExit
    L = lanes()
    only = [a for a in sys.argv[1:] if not a.startswith("--")] or list(L)
    os.makedirs("data", exist_ok=True)
    with open(MANIFEST, "a") as mf:
        for k in only:
            rec = dispatch(k, L[k])
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{k:24} -> {rec.get('run_id', 'ERROR ' + str(rec.get('error'))[:80])}"
                  f"  ({rec.get('goal_chars', 0)//1000}k)", flush=True)
