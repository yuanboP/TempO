"""Final pre-upload check: 20 Nodus agents over the supplement and the code artifact.

Both uploads are due today. Two earlier rounds each found real defects that the
author had already declared clean, so this round assumes the same and splits the
work finely enough that no lane can wave a whole document through.

Payloads are extracted locally because Nodus sandboxes cannot see this tree.
The appendix is compiled separately with the official AAAI style; the static
lanes remain useful for checking source and rendered output independently.

Harvest: python3 scripts/dispatch_finalcheck.py --harvest
"""
import json, os, re, subprocess, sys, zipfile

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex harness + kindle-alpha-api
ZIP = "output/rotcodebench-code-data.zip"
MANIFEST = "data/manifest_finalcheck.jsonl"
TEX = "paper/aaai-v9-strictframe"
MAIN_PDF = "output/aaai27-ready-to-submit/main-submitted.pdf"


def read(p, limit=70000):
    return open(p, errors="replace").read()[:limit]


def pdftext(path, limit=70000):
    result = subprocess.run(
        ["pdftotext", path, "-"], capture_output=True, text=True, check=True
    )
    return result.stdout[:limit]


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


CONTEXT = """You are the last check before two files are uploaded to an AAAI-27
submission: a supplementary PDF and a code/data ZIP. The main paper is submitted
and LOCKED; these two are due today and cannot be revised afterwards.

Two previous audit rounds each found real defects in material the author had
already declared clean, including a verification script whose central check was
vacuous and seven citations pointing at files that do not ship. Assume more
remain. Do not confirm; find the next one.

Rules that decide desk rejection or reviewer damage here:
- Double-blind: no author identity, institution, credentials, or pointer to the
  authors' own repository or dataset, anywhere, including inside data files.
  Third-party open-source URLs are the benchmark's own provenance and are fine.
- Max 7 pages of content and 9 total in the MAIN paper; the supplement is
  separate and not page-limited, but must be anonymous.
- The official aaai2027.sty must be used unmodified. Its Table 1 forbids, among
  others: \\tiny, \\setlength (except \\tabcolsep), \\textheight, \\topmargin,
  \\vspace{-, \\newpage, \\linespread, \\clearpage. Tables must be 10pt, or 9pt if
  necessary; \\resizebox on a table is forbidden by name. Commands that alter
  float behaviour are forbidden.
- An unfulfilled release claim counts as NO reproducibility evidence, so any
  path the supplement names must exist in the ZIP.
- The supplement is a standalone task-design appendix. It should not repeat
  aggregate results or re-derive statistics; other supporting records may be
  located in the shipped Code/Data archive. Flag contradictions and unfulfilled
  references, not the intentional absence of a duplicate results section.

Report only what you can point at in the payload."""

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
    supp = read(f"{TEX}/supplement.tex")
    main = pdftext(MAIN_PDF)
    listing = zlist()
    readme = zread("README.md")
    vclaims = zread("scripts/verify_claims.py")
    recompute = zread("scripts/recompute.py")
    streams = zread("record_streams/perfprep-ibis", limit=40000)
    streams2 = zread("record_streams/perfprep-crystal", limit=40000)
    taskfiles = zread("tasks/scored/perfprep-crystal", limit=40000)
    ctrltasks = zread("tasks/control/perfprep-celery", limit=30000)
    fcode_d = zread("analysis/failure_stage_coding.json", limit=45000)
    meta = zread("BUILD_METADATA.json", limit=20000)

    return {
        # ---------------- supplement, content and alignment (6)
        "promises-delivered": (
            "The LOCKED main paper defers specific things to the supplement. Extract "
            "EVERY such promise -- search for 'supplement', 'deferred', 'reported in', "
            "'gives the', 'enumerated in' -- and check each is delivered or clearly "
            "located in the shipped Code/Data archive. Distinguish a genuine dangling "
            "promise from an aggregate analysis intentionally omitted from this "
            "task-design appendix.\n\nMAIN:\n" + main
            + "\n\nSUPPLEMENT:\n" + supp),

        "duplication": (
            "The supplement is supposed to hold ONLY what the paper defers. Find every "
            "sentence, statistic or definition that restates something the main paper "
            "already says. Quote both sides for each.\n\nMAIN:\n" + main[:48000]
            + "\n\nSUPPLEMENT:\n" + supp),

        "supp-numbers": (
            "Check every number in the standalone supplement against the stated task "
            "specifications and "
            "against arithmetic. Recompute each percentage from its own fraction, check "
            "each stated total equals its parts, and flag any literal digit that "
            "contradicts another stated quantity.\n\nSUPPLEMENT:\n" + supp),

        "supp-macros": (
            "Check the standalone source statically. Find (a) "
            "every \\Macro{} used but never defined, (b) every \\ref target with no "
            "matching \\label, (c) "
            "unbalanced braces or environments, (d) \\cite keys. Missing any of these "
            "produces ?? in the PDF or a failed build.\n\nSUPPLEMENT:\n" + supp),

        "supp-prose": (
            "Read the supplement as prose, end to end, and find internal "
            "contradictions: a count stated two ways, a denominator that shifts, a "
            "sentence whose ordering implies the wrong arithmetic, a claim the "
            "surrounding text undercuts. A previous round found a paragraph whose "
            "sub-counts summed past its own total, so this class is known to occur "
            "here.\n\nSUPPLEMENT:\n" + supp),

        "supp-anonymity": (
            "Hunt the supplement for anything identifying: names, institutions, "
            "funders, grant numbers, acknowledgements, first-person prior work, "
            "distinctive tool or account names, URLs pointing anywhere the authors "
            "control. Note it legitimately cites 131 upstream open-source "
            "repositories as task provenance; judge whether that specific set could "
            "fingerprint the authors.\n\nSUPPLEMENT:\n" + supp),

        # ---------------- supplement, format and typography (4)
        "banned-commands": (
            "Check the standalone supplement against the AAAI banned list quoted "
            "above. Report each hit with "
            "its file and line context. Also check for any command that alters float "
            "behaviour, page geometry, or type size below the permitted floor.\n\n"
            "SUPPLEMENT:\n" + supp),

        "table-typography": (
            "AAAI requires tables in 10pt, or 9pt if necessary, and forbids "
            "\\resizebox on a table by name. Inspect every table in the generated "
            "supplement: what size command is in force, how many columns, whether any "
            "table is scaled, and whether a table this wide can be legible at the "
            "permitted size. Flag any table that has been made to fit rather than "
            "redesigned.\n\nSUPPLEMENT:\n" + supp),

        "float-and-layout": (
            "Check the supplement's preamble and body for anything that alters the "
            "kit's layout: float parameters, counters affecting float placement, "
            "geometry, spacing, \\FloatBarrier misuse, or manual page control. The "
            "author already removed several of these, so verify none returned and "
            "none were missed.\n\nSUPPLEMENT:\n" + supp),

        "verbatim-block": (
            "The task-design supplement should contain no verbatim coder prompt or "
            "verbatim file listing. Check any remaining verbatim block or long "
            "literal path, measure its longest line, and judge whether it fits a "
            "single-column AAAI page at the size used; flag any line that will "
            "overflow the margin.\n\nSUPPLEMENT:\n" + supp),

        # ---------------- artifact (7)
        "zip-citations": (
            "Every path the supplement names must exist in the ZIP. Extract EVERY "
            "path -- scripts, data files, directories -- and check each against the "
            "listing. This class of error has already been found twice in this "
            "document.\n\nSUPPLEMENT:\n" + supp + "\n\nZIP LISTING:\n" + listing),

        "zip-readme": (
            "The ZIP's README describes its own contents and gives run instructions. "
            "Check every claim in it against the actual listing: does each named file "
            "exist, is each count right, would each command work from the unpacked "
            "root?\n\nREADME:\n" + readme + "\n\nZIP LISTING:\n" + listing),

        "zip-anonymity-streams": (
            "349 extracted agent record streams ship in the artifact. These are "
            "verbatim agent output and the highest-risk content. Hunt for author "
            "identity, credentials, account-specific identifiers, or a URL pointing "
            "at a repository the AUTHORS control. Upstream open-source URLs are the "
            "benchmark's provenance and are expected; do not report those unless the "
            "specific URL could belong to the authors.\n\n" + streams + "\n\n"
            + streams2),

        "zip-anonymity-tasks": (
            "The shipped task directories contain instructions, environments, oracles "
            "and reference solutions. Hunt for author identity, private "
            "infrastructure, credentials, or internal codenames in any of them, and "
            "judge whether the directory naming itself leaks anything.\n\n"
            + taskfiles + "\n\n" + ctrltasks),

        "zip-verifier": (
            "verify_claims.py is the artifact's central reproducibility claim: it "
            "recomputes every quantity the supplement reports and exits nonzero on a "
            "mismatch. Attack it. Which checks genuinely recompute from primary rows, "
            "and which read a stored field? Are the statistics right? Can any check "
            "pass for the wrong reason?\n\n" + vclaims),

        "zip-recompute": (
            "recompute.py validates the shipped grid and regenerates the aggregate "
            "tables. Check its validation is actually strict: could a corrupted or "
            "truncated cell index still pass? Does it verify the aggregates byte for "
            "byte or only loosely? Would it catch a duplicated cell, a missing "
            "configuration, or a verdict outside the vocabulary?\n\n" + recompute),

        "zip-answer-leak": (
            "The artifact ships hidden oracles and the careful reference solution for "
            "every task, which is necessary for audit but would destroy the benchmark "
            "if an evaluated agent saw them. Check whether that risk is disclosed "
            "where a reader will see it, whether references are separated from the "
            "material an agent receives, and whether anything in the shipped task "
            "directory would leak the answer to an agent run through the normal entry "
            "point.\n\nREADME:\n" + readme + "\n\nTASK FILES:\n" + taskfiles
            + "\n\nLISTING:\n" + listing[:20000]),

        # ---------------- cross-cutting (3)
        "abstract-promises": (
            "The abstract states that the benchmark, its oracles, per-cell verdicts, "
            "validity records and coded trajectory evidence accompany the submission. "
            "AAAI treats an unfulfilled release promise as no reproducibility "
            "evidence. Check each of those five nouns against what the ZIP actually "
            "contains, and say for each whether a reviewer would agree it is "
            "delivered.\n\nMAIN PAPER:\n" + main[:30000] + "\n\nZIP LISTING:\n"
            + listing),

        "coding-evidence": (
            "The paper's mechanism claims rest on LLM-assigned codes. Check that the "
            "shipped coding records let a sceptic audit them: are the record-index "
            "citations and decisive quotes present per trajectory, can a quote be "
            "traced to the stream it came from, and is the pre-recheck assignment "
            "recoverable? Then judge whether the supplement tells the reader how to "
            "do that.\n\nCODING DATA:\n" + fcode_d + "\n\nSUPPLEMENT:\n"
            + supp[-22000:]),

        "build-metadata": (
            "BUILD_METADATA.json and MANIFEST.sha256 pin what shipped. Check the "
            "metadata against the listing: do the task lists match, are counts right, "
            "does anything in it leak a build path, a username, a timestamp that "
            "reveals a timezone, or a tool version that identifies the "
            "author?\n\nMETADATA:\n" + meta + "\n\nZIP LISTING:\n" + listing),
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
    json.dump(out, open("data/finalcheck_results.json", "w"), indent=1)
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
            print(f"{k:24} -> {rec.get('run_id', 'ERROR ' + str(rec.get('error'))[:80])}"
                  f"  ({rec.get('goal_chars', 0)//1000}k)", flush=True)
