"""Adversarial pre-submission audit: 20 Nodus agents (kindle-alpha-api).

Two questions the author cannot answer for himself because he already knows the
answer he wants: is anything in the five upload artifacts de-anonymizing, and is
anything a desk-reject risk under the AAAI-27 rules. Each agent gets ONE lane and
the extracted evidence for it, and is told to try to FAIL the submission.

Nodus sandboxes cannot see /Volumes/SSD, so every payload is extracted locally and
embedded in the goal. Lanes carry only the slice they need.

Harvest with: python3 scripts/dispatch_submitcheck.py --harvest
"""
import json, os, subprocess, sys, zipfile

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex harness + kindle-alpha-api
REL = "/Volumes/SSD/RotCodeBench-AAAI27-release-2026-07-29-v1/ready-to-submit-v1"
MANIFEST = "data/manifest_submitcheck.jsonl"


def pdftext(name):
    return subprocess.run(["pdftotext", f"{REL}/{name}", "-"],
                          capture_output=True, text=True).stdout


def ziplist(name):
    with zipfile.ZipFile(f"{REL}/{name}") as z:
        return "\n".join(sorted(z.namelist()))


def zipcat(name, want):
    """Concatenate the text files whose path contains any of `want`."""
    out = []
    with zipfile.ZipFile(f"{REL}/{name}") as z:
        for n in sorted(z.namelist()):
            if any(w in n for w in want) and not n.endswith("/"):
                try:
                    out.append(f"----- {n}\n" + z.read(n).decode("utf-8", "replace")[:6000])
                except Exception:
                    pass
    return "\n".join(out)[:120000]


CONTEXT = """You are auditing a paper ALREADY SUBMITTED to AAAI-27 (double-blind,
submission 46290). The main PDF and reproducibility checklist are uploaded and
LOCKED. Only the supplementary materials can still be changed, until 2026-07-31.

The five artifacts are:
  main.pdf           9 pages, AAAI-27 style, submitted
  supplement.pdf     14 pages, technical supplement, NOT yet uploaded
  code-data.zip      452 KB, 274 files, code and data supplement, NOT yet uploaded
  paper-source.zip   188 KB, LaTeX source, NOT yet uploaded, no slot chosen
  AAAI-checklist.pdf uploaded already

The relevant AAAI-27 rules:
  - Double-blind. The paper, supplement, code and data must all be anonymized.
  - Submissions must NOT contain pointers to supplementary material on the web,
    including anonymized repositories (Anonymous GitHub) and anonymous datasets.
  - Max 7 pages of content, max 9 pages total; pages 8-9 references only.
  - The official aaai2027.sty must be used unmodified; pdfLaTeX required.
  - Technical supplement <= 10 MB. Code and data supplement <= 50 MB.
  - Between the July 28 paper deadline and July 31, ONLY supplementary
    materials may be changed. Title, abstract, authors, topics, main PDF are locked.

YOUR JOB IS TO FAIL THIS SUBMISSION. Do not confirm that things look fine.
Hunt for the one thing that gets it desk-rejected or de-anonymized. Assume the
author is blind to his own leaks: he wrote it, so he does not notice that a
phrase, a path, a repository name, an acknowledgement, or a distinctive artifact
identifies him. If after genuine effort you find nothing in your lane, say so
plainly -- a false alarm costs the author real time, so report only what you can
point at in the evidence given."""

RULES = """
## Output -- print ONLY a JSON object (no prose, no markdown fence):
{
  "lane": "<your lane key>",
  "verdict": "CLEAN" | "CONCERN" | "BLOCKER",
  "findings": [
    {
      "severity": "blocker" | "concern" | "nit",
      "what": "one sentence: the defect",
      "evidence": "the exact quoted string or path from the payload -- never paraphrase",
      "why": "which rule it violates, or how it identifies the author",
      "fix": "what to change; say 'cannot fix, PDF locked' if it is in main.pdf"
    }
  ],
  "searched": "one sentence on what you actually checked, so a reader can tell effort from noise"
}
BLOCKER = would plausibly cause desk rejection or break anonymity.
CONCERN = a reviewer could reasonably object; not fatal.
Empty findings with verdict CLEAN is a valid and useful answer."""


def lanes():
    main, supp = pdftext("main.pdf"), pdftext("supplement.pdf")
    zl, sl = ziplist("code-data.zip"), ziplist("paper-source.zip")
    src = zipcat("paper-source.zip", [".tex", ".bib"])
    readme = zipcat("code-data.zip", ["README"])
    scripts = zipcat("code-data.zip", ["scripts/"])
    data = zipcat("code-data.zip", ["data/"])
    tasks = zipcat("code-data.zip", ["task.yaml", "prompt", "instruction"])

    return {
        # ---------- anonymity, 10 lanes ----------
        "anon-main-identity": ("Read main.pdf's full text. Find ANY string that "
            "could identify the author, affiliation, funder, or institution: names, "
            "initials, acknowledgements, grant numbers, city or campus names, "
            "'our group', 'we previously showed', internal project codenames.\n\n"
            + main),
        "anon-main-selfcite": ("Read main.pdf. Hunt ONLY for self-identifying "
            "citation patterns: citing an author's own work in first person, an "
            "'under review' reference that names a venue plus a distinctive title, "
            "or a citation to an artifact only this author could have.\n\n" + main),
        "anon-main-links": ("Read main.pdf. Extract EVERY URL, DOI, repository "
            "reference, dataset name and hostname. AAAI forbids pointers to "
            "supplementary material on the web, including anonymized repos. Decide "
            "for each whether it is a forbidden pointer or a legitimate citation of "
            "an upstream third-party project.\n\n" + main),
        "anon-supp-identity": ("Read supplement.pdf's full text. Same identity hunt "
            "as the main paper. The supplement is longer and less carefully read by "
            "its author, so it is the likelier leak.\n\n" + supp),
        "anon-supp-links": ("Read supplement.pdf. Extract every URL, repo, commit "
            "hash and hostname. It mentions GitHub commit and pull-request URLs from "
            "131 upstream repositories as task provenance. Judge: is citing upstream "
            "provenance a violation, and could the SPECIFIC set of repositories, "
            "commits or ecosystems chosen fingerprint the author?\n\n" + supp),
        "anon-zip-paths": ("Audit this file listing of code-data.zip for anything "
            "de-anonymizing in the PATHS alone: usernames, home directories, machine "
            "names, internal project names, dates that reveal a timezone.\n\n" + zl),
        "anon-zip-readme": ("Audit the README shipped inside code-data.zip. READMEs "
            "are where authors slip and write 'run this on my machine', an email, a "
            "lab name, or a repository URL.\n\n" + readme),
        "anon-zip-scripts": ("Audit the scripts shipped inside code-data.zip. Look "
            "for: hardcoded paths, API keys or tokens, account IDs, endpoint "
            "hostnames, author names in docstrings, git remotes, vendor account "
            "identifiers.\n\n" + scripts),
        # the single data lane overflowed the request limit at 122k chars, so it is
        # split rather than truncated: a leak in the dropped half would be invisible
        "anon-zip-data-a": ("Audit the data files shipped inside code-data.zip for "
            "embedded identity: file paths inside JSON, trial IDs encoding a "
            "hostname, model API account identifiers, absolute paths in stored "
            "records. This is the FIRST half of the data.\n\n" + data[:55000]),
        "anon-zip-data-b": ("Audit the data files shipped inside code-data.zip for "
            "embedded identity: file paths inside JSON, trial IDs encoding a "
            "hostname, model API account identifiers, absolute paths in stored "
            "records. This is the SECOND half of the data.\n\n" + data[55000:110000]),
        "anon-src-tex": ("Audit the LaTeX source in paper-source.zip, INCLUDING "
            "%-comments, which never appear in the PDF and are where authors leave "
            "their own names, TODOs, reviewer notes and draft affiliations.\n\n"
            + sl + "\n\n" + src),

        # ---------- desk-reject risk, 10 lanes ----------
        "desk-pagelimit": ("AAAI-27: max 7 pages of content, max 9 total, pages 8-9 "
            "references ONLY. Using the page markers in this extracted text, "
            "determine where content ends and references begin, and whether any "
            "non-reference content appears on pages 8 or 9.\n\n" + main),
        "desk-style": ("The paper claims to use the unmodified official aaai2027.sty "
            "with pdfLaTeX. Inspect the source for evidence of style tampering: "
            "redefined margins, \\geometry, changed \\textheight or \\textwidth, "
            "font size hacks, \\vspace abuse to reclaim space, patched kit internals.\n\n"
            + src),
        "desk-anon-policy": ("Judge the submission against AAAI's anonymity POLICY "
            "as opposed to literal name strings: does the paper reveal identity "
            "through the artifact it promises, a distinctive benchmark name that is "
            "already public, prior talks, or a preprint that would be findable by "
            "title? The benchmark is called RotCodeBench.\n\n" + main),
        "desk-dualsub": ("Check for dual-submission and prior-publication risk. The "
            "author attested that no substantially similar version is under review "
            "elsewhere and that simultaneous submissions are cited anonymously as "
            "'under review'. Does the text contradict either attestation?\n\n" + main),
        "desk-supprules": ("Judge supplement.pdf against the supplementary rules: it "
            "must be anonymized, must be self-contained enough to be optional (the "
            "MAIN paper must stand alone), and must not be used to evade the page "
            "limit by carrying content the main paper depends on. Does the main paper "
            "depend on the supplement for any load-bearing claim?\n\nMAIN:\n"
            + main[:40000] + "\n\nSUPPLEMENT:\n" + supp[:60000]),
        "desk-checklist": ("The reproducibility checklist is uploaded and locked. The "
            "abstract promises that the benchmark, oracles, per-cell verdicts, "
            "validity records and coded trajectory evidence 'accompany this "
            "submission'. AAAI says an unfulfilled release promise counts as NO "
            "reproducibility evidence. Given this file listing of what is actually "
            "shipped, is every promise in the abstract fulfilled?\n\nABSTRACT + PAPER:\n"
            + main[:30000] + "\n\nSHIPPED:\n" + zl),
        "desk-citations": ("Audit the bibliography for desk-reject-adjacent defects: "
            "broken or missing entries, '?' unresolved references, citations to "
            "nonexistent work, arXiv IDs that do not match titles, duplicated "
            "entries, entries that would reveal the author.\n\n" + src),
        "desk-numbers": ("Hunt for internal numerical contradictions between the main "
            "paper and the supplement: a count stated one way in one and another way "
            "in the other, percentages that do not match their fractions, denominators "
            "that shift between sections. A reviewer who finds one assumes more.\n\n"
            "MAIN:\n" + main + "\n\nSUPPLEMENT:\n" + supp[:60000]),
        "desk-claims": ("Adversarially check the paper's central factual claims "
            "against its own reported numbers. Specifically: it says oracles are "
            "'rule-based ... never an LLM judge', and separately reports an LLM-coded "
            "trajectory taxonomy. Is that distinction stated clearly enough that a "
            "reviewer cannot accuse the paper of hiding an LLM judge?\n\nMAIN:\n"
            + main + "\n\nSUPPLEMENT:\n" + supp[:60000]),
        "desk-tasknames": ("The benchmark ships task definitions and prompts. Check "
            "whether any prompt, task name or instruction leaks the author's identity, "
            "an internal codename, or a private infrastructure detail (harness names, "
            "vendor accounts, cluster names).\n\n" + tasks),
    }


def dispatch(key, body):
    goal = f"{CONTEXT}\n\n# Your lane: **{key}**\n{body}\n{RULES}"
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are an adversarial pre-submission auditor. Your "
         "final message must be ONLY the JSON object -- no prose, no markdown fence.",
         "--goal", goal],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"lane": key, "run_id": d.get("id") or d["run"]["id"],
                "goal_chars": len(goal)}
    except Exception:
        return {"lane": key, "error": (r.stdout + r.stderr)[-300:]}


def harvest():
    seen = [json.loads(l) for l in open(MANIFEST)]
    for rec in seen:
        if "run_id" not in rec:
            print(f"{rec['lane']:22} DISPATCH-ERROR {rec.get('error','')[:80]}")
            continue
        r = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True)
        print(f"===== {rec['lane']}\n{r.stdout[-4000:]}\n")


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
            print(f"{k:22} -> {rec.get('run_id', 'ERROR ' + str(rec.get('error'))[:90])}"
                  f"  ({rec.get('goal_chars', 0)//1000}k chars)", flush=True)
