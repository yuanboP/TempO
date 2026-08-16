"""Upload-day cross-audit: 20 Nodus agents over the finished deliverables.

Three earlier rounds each found real defects in material already declared clean,
including a verification script whose central check was vacuous, seven citations
resolving to nothing, and a "verbatim" prompt whose category definitions were an
unexpanded format placeholder. Assume the same here.

Half the lanes target the three patch contrasts, which are new since the last
round and have never been audited: a side-by-side claim that two patches differ
only in cost is exactly the kind of thing that is persuasive when true and fatal
when overstated.

Harvest: python3 scripts/dispatch_uploadcheck.py --harvest
"""
import json, os, re, subprocess, sys, zipfile

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex harness + kindle-alpha-api
REL = "output/aaai27-ready-to-submit"
ZIP = f"{REL}/rotcodebench-code-data.zip"
MANIFEST = "data/manifest_uploadcheck.jsonl"


def pdftext(name, limit=90000):
    return subprocess.run(["pdftotext", f"{REL}/{name}", "-"],
                          capture_output=True, text=True).stdout[:limit]


def zread(*want, limit=60000):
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
        return "\n".join(f"{i.file_size:>9}  {i.filename}" for i in z.infolist())


CONTEXT = """You are auditing the finished deliverables for an AAAI-27 submission
on the day they are uploaded. The main paper is sealed and cannot change. The
supplementary PDF, the reproducibility checklist and the code/data ZIP are the
files going up.

The paper's claim: coding agents produce functionally correct patches that
violate a performance constraint the request never states. The supplement now
shows three matched patch contrasts -- the same model at the same effort, with
and without one sentence naming the invariant -- for Crystal, Taskflow and
Aiohttp. Those three are NEW and have never been audited.

Rules that decide desk rejection or reviewer damage:
- Double-blind. No author identity, institution, credentials, or pointer to a
  repository the authors control, anywhere, including inside data files and
  inside quoted patch excerpts. Upstream open-source URLs are the benchmark's
  own provenance and are expected.
- AAAI rejects files containing Type-3 fonts.
- An unfulfilled release claim counts as NO reproducibility evidence, so every
  path the supplement names must exist in the ZIP.
- A side-by-side comparison that overstates its own difference is worse than no
  comparison: if the two patches differ in ways beyond the one being claimed,
  say so.

Three previous rounds found defects the author had already called clean. Do not
confirm; find the next one. Report only what you can point at in the payload."""

RULES = """
## Output -- print ONLY a JSON object, no prose, no fence:
{
  "lane": "<lane key>",
  "verdict": "CLEAN" | "CONCERN" | "BLOCKER",
  "findings": [
    {"severity": "blocker" | "concern" | "nit",
     "what": "one sentence",
     "evidence": "exact quoted line or value from the payload, never paraphrased",
     "why": "what breaks or which rule it violates",
     "fix": "smallest change that fixes it"}
  ],
  "searched": "one sentence on what you actually checked"
}
Empty findings with verdict CLEAN is a valid and useful answer."""


def lanes():
    supp = pdftext("technical-supplement.pdf")
    main = pdftext("main-submitted.pdf")
    check = pdftext("reproducibility-checklist.pdf", 30000)
    pairs = zread("selected_patch_pairs.json", limit=75000)
    listing = zlist()
    readme = zread("README.md")
    vclaims = zread("scripts/verify_claims.py", limit=30000)
    fcode_d = zread("analysis/failure_stage_coding.json", limit=40000)
    interv = zread("analysis/localized_intervention.json", limit=25000)
    idx = zread("canonical_cell_index.json", limit=45000)
    crystal = zread("tasks/scored/perfprep-crystal", limit=35000)
    taskflow = zread("tasks/scored/perfprep-taskflow", limit=35000)
    notes = open(f"{REL}/SUBMISSION-NOTES.txt").read()

    return {
        # ---------------- the three new patch contrasts (7 lanes)
        "pairs-vs-data": (
            "The supplement claims three matched contrasts. Check each against the "
            "released record they cite: do the trial IDs, models, tiers and verdicts "
            "in data/selected_patch_pairs.json match what the supplement says, and do "
            "those trials appear with those verdicts in the cell index?\n\n"
            "SUPPLEMENT:\n" + supp + "\n\nPAIRS DATA:\n" + pairs),

        "pairs-numbers": (
            "The contrasts state hard numbers: Taskflow 241 individual pushes against "
            "a limit of 24 with branch counts 43,668 and 43,010 against 240,000; "
            "Aiohttp 400 constructions against 8; Crystal a full scan against an "
            "index. Verify every one against the pairs data and the task oracles. A "
            "number that cannot be traced is worse here than no number.\n\n"
            "SUPPLEMENT:\n" + supp[:45000] + "\n\nPAIRS DATA:\n" + pairs[:35000]),

        "pairs-overclaim": (
            "The comparison's persuasive force is that the two patches differ ONLY in "
            "cost, with functionality equal. Read the excerpts and check that: do the "
            "two sides touch the same files, is the functional behaviour actually "
            "identical, and does either side change anything the claim does not "
            "mention? If a pair differs in more than the stated way, the contrast is "
            "overstated.\n\n" + pairs),

        "pairs-selection": (
            "Three pairs were selected from 102 intervention pairs. That is a "
            "selection, and a reviewer will ask how. Check whether the supplement "
            "discloses the selection rule, whether these three are representative or "
            "the most flattering, and whether the shipped data lets a reader see the "
            "other 99.\n\nSUPPLEMENT:\n" + supp + "\n\nINTERVENTION DATA:\n" + interv),

        "pairs-anonymity": (
            "The patch excerpts are verbatim agent-produced code. Hunt them for "
            "anything identifying: usernames, home directories, host names, account "
            "identifiers, internal tool names, or a URL pointing at a repository the "
            "authors control.\n\n" + pairs),

        "pairs-vs-oracle": (
            "Check the two contrasts against the actual shipped oracles for Crystal "
            "and Taskflow: is the quantity the supplement says the oracle counts the "
            "quantity it actually counts, and are the stated thresholds the "
            "thresholds in the code?\n\nSUPPLEMENT:\n" + supp[:40000]
            + "\n\nCRYSTAL TASK:\n" + crystal + "\n\nTASKFLOW TASK:\n" + taskflow),

        "figure-five": (
            "Figure 5 presents the three contrasts. Judge it as a reviewer sees it: "
            "does the caption claim more than the figure shows, is the left/right "
            "convention stated, are the excerpts labelled with their trial, and could "
            "a reader mistake a shortened excerpt for the whole patch?\n\n"
            "SUPPLEMENT:\n" + supp),

        # ---------------- final format and anonymity (5)
        "supp-anonymity": (
            "Hunt the entire supplement text for anything identifying: names, "
            "institutions, funders, grants, acknowledgements, first-person prior work, "
            "distinctive account or tool names, URLs the authors control.\n\n" + supp),

        "checklist-consistency": (
            "The reproducibility checklist is a separate upload and its answers must "
            "match what the paper and artifact actually do. Check every answer against "
            "the paper: anything claimed as provided must be provided, and anything "
            "answered 'yes' must be true.\n\nCHECKLIST:\n" + check
            + "\n\nPAPER:\n" + main[:40000] + "\n\nZIP LISTING:\n" + listing[:18000]),

        "submission-notes": (
            "SUBMISSION-NOTES.txt makes factual claims about the files: page counts, "
            "sizes, font types, and that the sealed main is byte-for-byte unchanged. "
            "Check each claim against the evidence available, and flag any that is "
            "unverifiable or wrong.\n\nNOTES:\n" + notes
            + "\n\nSUPPLEMENT TEXT (for page/content claims):\n" + supp[:40000]),

        "desk-reject-sweep": (
            "Sweep the supplement for anything that could draw a format objection: "
            "type sizes below the permitted floor in tables, scaled tables, altered "
            "float or page geometry, unresolved ?? references, overfull lines running "
            "into the margin, figures whose labels are smaller than nine point.\n\n"
            + supp),

        "supp-vs-main": (
            "Check both directions between the sealed paper and the supplement. Does "
            "the supplement restate anything the paper already says? Does the paper "
            "promise anything the supplement does not deliver? Quote both sides.\n\n"
            "MAIN:\n" + main + "\n\nSUPPLEMENT:\n" + supp[:45000]),

        # ---------------- artifact (8)
        "zip-citations": (
            "Every path the supplement names must exist in the ZIP. Extract EVERY "
            "path and check each against the listing. This class of error has been "
            "found twice already in this document.\n\nSUPPLEMENT:\n" + supp
            + "\n\nZIP LISTING:\n" + listing),

        "zip-readme": (
            "Check every claim in the artifact README against the actual listing: "
            "does each named file exist, is each count right, would each command run "
            "from the unpacked root?\n\nREADME:\n" + readme
            + "\n\nZIP LISTING:\n" + listing),

        "zip-verifier": (
            "verify_claims.py is the artifact's central reproducibility claim. Attack "
            "it: which checks genuinely recompute from primary rows, which read a "
            "stored field, are the statistics right, and can any check pass for the "
            "wrong reason or be made to pass by deleting evidence?\n\n" + vclaims),

        "zip-anonymity": (
            "Hunt the shipped data files for author identity, credentials, private "
            "paths, account identifiers, or timestamps revealing a timezone.\n\n"
            "CELL INDEX:\n" + idx + "\n\nCODING DATA:\n" + fcode_d[:25000]),

        "zip-integrity": (
            "The ZIP ships MANIFEST.sha256 and BUILD_METADATA.json. Judge whether they "
            "actually pin what shipped: does the metadata's task list match the "
            "directories present, are the counts right, and would a swapped or "
            "truncated file be caught?\n\nZIP LISTING:\n" + listing
            + "\n\nREADME:\n" + readme),

        "abstract-promises": (
            "The abstract says the benchmark, its oracles, per-cell verdicts, validity "
            "records and coded trajectory evidence accompany the submission. Check each "
            "of those five against the ZIP and say for each whether a reviewer would "
            "agree it is delivered.\n\nPAPER:\n" + main[:32000]
            + "\n\nZIP LISTING:\n" + listing),

        "coding-auditability": (
            "The paper's mechanism claims rest on LLM-assigned codes. Check the shipped "
            "coding records let a sceptic audit them: record-index citations and "
            "decisive quotes present per trajectory, quotes traceable to the streams, "
            "pre-recheck assignment recoverable, and the supplement telling the reader "
            "how.\n\nCODING DATA:\n" + fcode_d + "\n\nSUPPLEMENT:\n" + supp[-25000:]),

        "intervention-consistency": (
            "Check the intervention data against everything the supplement says about "
            "it: 102 pairs, the transition table, the per-configuration rates, the "
            "Kimi trial scored as a failure rather than dropped, and the three "
            "contrasts drawn from it.\n\nINTERVENTION DATA:\n" + interv
            + "\n\nSUPPLEMENT:\n" + supp[-30000:]),
    }


def dispatch(key, body):
    goal = f"{CONTEXT}\n\n# Your lane: **{key}**\n{body}\n{RULES}"
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are the last adversarial check before upload. Your "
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
                out[rec["lane"]] = {"verdict": "UNPARSED",
                                    "raw": (d.get("finalOutput") or "")[:400]}
    json.dump(out, open("data/uploadcheck_results.json", "w"), indent=1)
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
            print(f"{k:26} -> {rec.get('run_id', 'ERROR ' + str(rec.get('error'))[:80])}"
                  f"  ({rec.get('goal_chars', 0)//1000}k)", flush=True)
