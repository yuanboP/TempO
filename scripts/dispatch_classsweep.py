"""Defect-class sweep: 20 Nodus agents, one per class, across the whole codebase.

Previous rounds audited by artifact. That found instances and missed siblings:
the float ban was fixed for \\floatpagefraction and missed \\textfraction and three
\\setcounter float limits; the stream check was fixed for a missing directory and
missed a missing file, then missed an empty one; the blob detector learned Python
encodings and not shell ones; the intervention population was corrected in the
builder and left stale in RECOMPUTE and in the README.

So this round is organised by CLASS. Each lane takes one defect that has already
occurred here at least once and sweeps every other place the same class could
live: the other branches of the same function, the other constants in the same
file, the generator as well as its output, and the three copies of every number
that live in the paper, the supplement and the artifact README.

A lane that reports only the instance already fixed has failed its brief.

Harvest: python3 scripts/dispatch_classsweep.py --harvest
"""
import json, os, re, subprocess, sys, zipfile

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex harness + kindle-alpha-api
REL = "output/aaai27-ready-to-submit"
DATA_ZIP = f"{REL}/rotcodebench-code-data.zip"
SRC_ZIP = f"{REL}/rotcodebench-supplement-source.zip"
MANIFEST = "data/manifest_classsweep.jsonl"


def read(p, limit=None):
    s = open(p, errors="replace").read()
    return s[:limit] if limit else s


def zget(zpath, *want):
    out = []
    with zipfile.ZipFile(zpath) as z:
        for n in sorted(z.namelist()):
            if any(w in n for w in want) and not n.endswith("/"):
                try:
                    out.append(f"----- {n}\n" + z.read(n).decode("utf-8", "replace"))
                except Exception:
                    pass
    return "\n".join(out)


def zlist():
    with zipfile.ZipFile(DATA_ZIP) as z:
        return "\n".join(f"{i.file_size:>9}  {i.filename}" for i in z.infolist())


def pdftext(name):
    return subprocess.run(["pdftotext", f"{REL}/{name}", "-"],
                          capture_output=True, text=True).stdout


CONTEXT = """You are sweeping a defect CLASS across an AAAI-27 submission that is
uploaded today. The main paper is sealed; the supplementary PDF and the code/data
ZIP are the files going up.

Each class below has already produced at least one real defect in this codebase.
The fix was applied at the place it was found. Your job is to decide whether the
same class survives somewhere else, because in this project it repeatedly has:

- the float ban was fixed for \\floatpagefraction and missed \\textfraction and
  three \\setcounter float limits, because the checklist matched the string
  "\\float" rather than the rule
- the missing-evidence check was fixed for a missing DIRECTORY and missed a
  missing FILE, then missed an EMPTY file
- the encoded-patch detector learned Python's b64decode and not shell's
  "base64 -d | gzip -dc"
- the reference lookup checked solution/ and missed the one task that keeps its
  references at the task root
- the intervention population changed from 34 pairs to 102 and was corrected in
  the builder while staying stale in an embedded validator and in the README

Report only what you can point at in the payload. A finding that merely restates
the instance already fixed is not useful; the question is where else it lives."""

RULES = """
## Output -- print ONLY a JSON object, no prose, no fence:
{
  "lane": "<lane key>",
  "verdict": "CLEAN" | "CONCERN" | "BLOCKER",
  "findings": [
    {"severity": "blocker" | "concern" | "nit",
     "what": "one sentence naming the NEW location, not the one already fixed",
     "evidence": "exact quoted line from the payload",
     "why": "why the same class applies here",
     "fix": "smallest change"}
  ],
  "swept": "list what you actually enumerated, so a reader can tell coverage from spot-checking"
}
Empty findings with verdict CLEAN is valid IF you enumerated the whole class."""


def lanes():
    verifier = zget(DATA_ZIP, "scripts/verify_claims.py")
    recompute = zget(DATA_ZIP, "scripts/recompute.py")
    regression = zget(DATA_ZIP, "scripts/regression_check.py")
    builder = read("scripts/build_review_artifact.py")
    supp_tex = zget(SRC_ZIP, "supplement.tex")
    readme = zget(DATA_ZIP, "README.md")
    meta = zget(DATA_ZIP, "BUILD_METADATA.json")
    supp = pdftext("technical-supplement.pdf")
    main = pdftext("main-submitted.pdf")
    listing = zlist()
    notes = read(f"{REL}/SUBMISSION-NOTES.txt")

    return {
        # ---- class: a check that passes when its evidence is removed or degraded
        "class-absent-evidence": (
            "CLASS: a check that still passes when the evidence it needs is gone. "
            "Already fixed: missing streams directory, missing stream file, empty "
            "stream, duplicated intervention row, altered baseline verdict. Sweep "
            "verify_claims.py for EVERY other way to remove or degrade evidence and "
            "still pass: truncated JSON, an analysis file replaced by an empty list, "
            "a key deleted from a record, a task directory removed, a manifest entry "
            "dropped. Name each surviving hole.\n\n" + verifier),

        "class-absent-evidence-recompute": (
            "Same class, different script. Sweep recompute.py and "
            "regression_check.py for every way to remove or degrade evidence and "
            "still exit zero.\n\nRECOMPUTE:\n" + recompute
            + "\n\nREGRESSION:\n" + regression),

        # ---- class: expectation derived from the data it is meant to check
        "class-self-derived": (
            "CLASS: a validator that derives its expectation FROM the data it is "
            "checking, so fabricated data defines itself as correct. Already fixed: "
            "recompute derived the configuration set from the shipped cells; the "
            "reliability figures were read out of a stored summary; intervention "
            "rates were computed from summary rows without joining to the grid. Sweep "
            "all three scripts for every remaining expectation that is not pinned to "
            "an independent source.\n\nVERIFY:\n" + verifier
            + "\n\nRECOMPUTE:\n" + recompute + "\n\nREGRESSION:\n" + regression),

        # ---- class: a pattern too narrow or too broad
        "class-narrow-pattern": (
            "CLASS: a regex or membership test that is narrower or broader than the "
            "rule it implements. Already fixed: a case-insensitive home-path pattern "
            "matched an HTTP route and corrupted JSON; an encoded-patch detector knew "
            "Python encodings and not shell ones. Sweep the builder for EVERY regex "
            "and every literal list, and judge each against the rule it stands for: "
            "the secret patterns, the PII list, the private-host pattern, the ignored "
            "names and suffixes, the verdict vocabulary.\n\n" + builder[:80000]),

        "class-narrow-pattern-verifier": (
            "Same class inside the shipped verifier: every regex and literal set. In "
            "particular the stopword list, the source-extension whitelist, the "
            "identifier pattern, the blob detector and the quote-matching rule. For "
            "each, say what it would wrongly include or wrongly exclude.\n\n"
            + verifier),

        # ---- class: two locations for the same artifact
        "class-two-locations": (
            "CLASS: the same logical artifact living in two places, where code looks "
            "in one. Already fixed: reference_careful lives under solution/ for "
            "sixteen tasks and at the task root for one. Sweep the shipped tasks for "
            "EVERY other file that appears at inconsistent paths across the 28 task "
            "directories -- oracles, setup scripts, tests, instructions -- and say "
            "which shipped script would miss the odd one out.\n\nLISTING:\n" + listing
            + "\n\nVERIFY (for what it looks up):\n" + verifier[:25000]),

        # ---- class: a constant left stale after a scope change
        "class-stale-constant": (
            "CLASS: a number that changed once and was updated in some copies only. "
            "Known scope changes in this project: the pool went from 24 tasks to 17, "
            "the intervention from 2 arms and 34 pairs to 6 arms and 102, the grid to "
            "442 cells. Sweep the builder, the shipped README, BUILD_METADATA and the "
            "submission notes for EVERY hardcoded count and check it against the "
            "listing.\n\nBUILDER:\n" + builder[:45000] + "\n\nREADME:\n" + readme
            + "\n\nMETADATA:\n" + meta + "\n\nNOTES:\n" + notes
            + "\n\nLISTING:\n" + listing[:20000]),

        "class-stale-three-copies": (
            "Same class, across documents: every number that appears in the paper, "
            "the supplement and the artifact README must agree. Enumerate every "
            "number that appears in more than one of them and report each "
            "disagreement.\n\nPAPER:\n" + main + "\n\nSUPPLEMENT:\n" + supp),

        # ---- class: a claim naming a path that does not ship
        "class-dangling-path-supp": (
            "CLASS: prose naming a file, directory or command that does not exist. "
            "Already fixed twice: seven scripts cited and two shipped, and a LICENSE "
            "listed in a manifest not in the archive. Sweep THE SUPPLEMENT for EVERY "
            "path, filename, directory and command, and check each against the "
            "complete listing.\n\nSUPPLEMENT:\n" + supp + "\n\nLISTING:\n" + listing),
        "class-dangling-path-artifact": (
            "Same class, the artifact's own documents: sweep the shipped README and "
            "the submission notes for EVERY path, filename, directory and command and "
            "check each against the complete listing. The README's commands must also "
            "run from where a reviewer actually lands after "
            "unzipping.\n\nREADME:\n" + readme + "\n\nNOTES:\n" + notes
            + "\n\nLISTING:\n" + listing),

        # ---- class: a forward reference that resolves to nothing
        "class-dangling-reference": (
            "CLASS: text promising something that is not there. Already fixed: a "
            "sentence promising 'the table below' where the counts were in prose. "
            "Sweep the rendered supplement for EVERY 'below', 'above', 'following', "
            "'the table', 'the figure', 'Section X', 'as shown' and check each "
            "resolves to something that actually appears.\n\n" + supp),

        # ---- class: placeholder or template shipped as final
        "class-placeholder": (
            "CLASS: template or placeholder text shipped as if final. Already fixed: "
            "a verbatim coder prompt still containing {taxonomy}, its unexpanded "
            "format placeholder. Sweep the supplement source and the shipped README "
            "for every remaining brace placeholder, TODO, FIXME, XXX, lorem, "
            "'TBD', 'placeholder', or sentence that reads as a note to self.\n\n"
            "SOURCE:\n" + supp_tex + "\n\nREADME:\n" + readme),

        # ---- class: format rules enumerated by keyword rather than by rule
        "class-format-rule": (
            "CLASS: a format check implemented by string match rather than by the "
            "rule. Already fixed: a float ban that matched '\\float' and missed "
            "\\textfraction and three \\setcounter float limits. Sweep the supplement "
            "source for EVERY command that alters type size, spacing, float "
            "behaviour, page geometry or line breaking, whatever it is called, and "
            "judge each against the kit's rules rather than against a "
            "list.\n\n" + supp_tex),

        "class-typesize": (
            "CLASS: type below the permitted floor. Already fixed: two verbatim "
            "blocks at seven point. Sweep the supplement source for EVERY size "
            "command and every environment that inherits one, including inside "
            "tables, captions, figure labels and the manifest listing, and state the "
            "effective point size of each.\n\n" + supp_tex),

        # ---- class: generator and output disagreeing
        "class-generator-drift": (
            "CLASS: a generated file and its generator disagreeing, or a generator "
            "whose embedded validator was not updated with it. Already fixed: the "
            "builder moved to six intervention arms while its embedded RECOMPUTE "
            "still asserted the two-arm population. Sweep the builder for every "
            "embedded string constant that duplicates logic or numbers found "
            "elsewhere in the same file.\n\n" + builder[:80000]),

        # ---- class: anonymity by blacklist
        "class-anonymity-blacklist": (
            "CLASS: anonymity enforced by a list of known strings, which cannot catch "
            "what is not on the list. Enumerate what the builder's PII list, secret "
            "patterns and host pattern would MISS: a co-author's name, a lab name, a "
            "grant number, an internal project codename, a Slack or ticket "
            "identifier, a cloud account number. Then check the shipped artifact for "
            "each category you name.\n\nBUILDER:\n" + builder[:50000]
            + "\n\nLISTING:\n" + listing[:20000] + "\n\nREADME:\n" + readme),

        # ---- class: a claim about the artifact that the artifact cannot support
        "class-unsupportable-claim": (
            "CLASS: a sentence asserting something the shipped material cannot "
            "demonstrate. Read the supplement's claims about the artifact -- what it "
            "contains, what the scripts verify, what a reviewer can reproduce -- and "
            "for each, decide whether the listing and the scripts actually support "
            "it.\n\nSUPPLEMENT:\n" + supp + "\n\nVERIFY:\n" + verifier[:22000]),

        # ---- class: cross-document promise
        "class-paper-promise": (
            "CLASS: the sealed paper deferring something the supplement does not "
            "deliver. Extract EVERY deferral from the paper -- 'in the supplement', "
            "'the supplement gives', 'reported in', 'enumerated in', 'released' -- "
            "and check each against the supplement and the "
            "listing.\n\nPAPER:\n" + main + "\n\nSUPPLEMENT:\n" + supp[:40000]),

        # ---- class: the disclosed exception
        "class-disclosed-exception": (
            "CLASS: a stated exception that is either wrong or incomplete. The "
            "artifact now discloses that 25 Lodash coder bundles carry no efficient "
            "reference. Check that disclosure: is 25 the right number, is Lodash the "
            "only affected task, and does every place that could mislead a reader "
            "carry the caveat -- the README, the supplement, and the script "
            "output?\n\nREADME:\n" + readme + "\n\nSUPPLEMENT:\n" + supp[:35000]
            + "\n\nVERIFY:\n" + verifier[:25000]),

        # ---- class: the tamper test that does not tamper enough
        "class-tamper-coverage": (
            "CLASS: a tamper test whose variants do not cover the class. The author "
            "has tested: delete the streams directory, delete one stream, empty a "
            "stream, duplicate an intervention row, alter a baseline verdict. Design "
            "the tamper tests that are still missing, name what each would prove, and "
            "predict which the shipped verifier would fail to catch.\n\n" + verifier),
    }


def dispatch(key, body):
    goal = f"{CONTEXT}\n\n# Your lane: **{key}**\n{body}\n{RULES}"
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You sweep a defect class, not a file. Your final message "
         "must be ONLY the JSON object -- no prose, no fence.",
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
    json.dump(out, open("data/classsweep_results.json", "w"), indent=1)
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
            print(f"{k:32} -> {rec.get('run_id', 'ERROR ' + str(rec.get('error'))[:70])}"
                  f"  ({rec.get('goal_chars', 0)//1000}k)", flush=True)
