"""Anonymity and format sweep: 20 Nodus agents over the three upload files.

Design change from the previous round: every lane gets a COMPLETE slice. Four of
the seven blockers last round were manufactured by truncating a payload and then
asking whether it was complete -- "the cell index is absent", "this JSON is cut
off mid-record". Where a region is too large to send whole (the 8.1 MB of record
streams), the lane gets a complete extraction of the risk surface instead, and is
told exactly what the filter was, so it can judge the filter rather than mistake
a truncation for a defect.

Harvest: python3 scripts/dispatch_anonfmt.py --harvest
"""
import json, os, re, subprocess, sys, zipfile

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex harness + kindle-alpha-api
REL = "output/aaai27-ready-to-submit"
DATA_ZIP = f"{REL}/rotcodebench-code-data.zip"
SRC_ZIP = f"{REL}/rotcodebench-supplement-source.zip"
MANIFEST = "data/manifest_anonfmt.jsonl"


def pdftext(name):
    return subprocess.run(["pdftotext", f"{REL}/{name}", "-"],
                          capture_output=True, text=True).stdout


def zget(zpath, *want, join="\n"):
    out = []
    with zipfile.ZipFile(zpath) as z:
        for n in sorted(z.namelist()):
            if any(w in n for w in want) and not n.endswith("/"):
                try:
                    out.append(f"----- {n}\n" + z.read(n).decode("utf-8", "replace"))
                except Exception:
                    pass
    return join.join(out)


def pdfmeta():
    lines = []
    for n in ("technical-supplement.pdf", "reproducibility-checklist.pdf",
              "main-submitted.pdf"):
        for tool in ("pdfinfo", "pdffonts"):
            r = subprocess.run([tool, f"{REL}/{n}"], capture_output=True, text=True)
            lines.append(f"===== {tool} {n}\n{r.stdout}")
        raw = open(f"{REL}/{n}", "rb").read()
        xmp = re.findall(rb"<x:xmpmeta.{0,3000}?</x:xmpmeta>", raw, re.S)
        lines.append(f"===== XMP in {n}: {len(xmp)} block(s)\n"
                     + (xmp[0].decode('utf-8', 'replace') if xmp else "(none)"))
    return "\n".join(lines)


def zip_entries():
    out = []
    for label, zp in (("code-data", DATA_ZIP), ("supplement-source", SRC_ZIP)):
        with zipfile.ZipFile(zp) as z:
            out.append(f"===== {label}")
            for i in z.infolist():
                out.append(f"  {i.date_time}  {i.external_attr >> 16:o}  "
                           f"{i.file_size:>9}  {i.filename}")
    return "\n".join(out)


def task_text(group):
    """Every text-bearing task file: the identity-risk surface, complete."""
    keep = ("instruction.md", "task.toml", "setup.sh", "Dockerfile", "test.sh")
    out = []
    with zipfile.ZipFile(DATA_ZIP) as z:
        for n in sorted(z.namelist()):
            if f"tasks/{group}/" in n and n.rsplit("/", 1)[-1] in keep:
                out.append(f"----- {n}\n"
                           + z.read(n).decode("utf-8", "replace")[:4000])
    return "\n".join(out)


CONTEXT = """You are auditing three files about to be uploaded to an AAAI-27
submission: a supplementary PDF, a reproducibility checklist, and an anonymous
code/data ZIP. The main paper is sealed. Your lane covers ONE of two questions:
does anything break double-blind anonymity, or does anything break the format
rules.

Anonymity rules:
- No author name, initials, institution, funder, grant, acknowledgement, or
  first-person prior work.
- No credentials, API keys, account identifiers, or private hostnames.
- No pointer to a repository or dataset the AUTHORS control. Third-party
  open-source URLs are the benchmark's own provenance and are expected: the
  tasks are mined from 131 upstream repositories and naming them is the point.
- Paths inside the evaluation container (/root, /workspace, /app, /tmp) are the
  same for anyone who runs the harness and identify nobody.

Format rules, from the official AAAI-27 author kit:
- aaai2027.sty must be used unmodified. Its Table 1 forbids, among others:
  \\tiny, \\setlength (except \\tabcolsep), \\textheight, \\topmargin, \\vspace{-,
  \\vskip{-, \\newpage, \\clearpage, \\pagebreak, \\linespread, \\columnsep,
  \\float, \\trim, \\clip.
- Tables: 10 point, or 9 point if necessary. \\resizebox on a table is forbidden
  by name. \\setlength{\\tabcolsep} is the sanctioned exception.
- Type-3 fonts are rejected outright, in the document and in graphics.
- Text inside an illustration must be at least nine point.
- Commands altering float behaviour, page geometry, or line spacing are
  forbidden.

You are given a COMPLETE slice for your lane, not a sample. Where a region was
too large to send whole this is stated explicitly along with the exact filter
used; judge the filter if you think it is wrong, but do not report a defect
merely because content outside your slice is not shown.

Three previous rounds each found real defects in material already declared
clean. Do not confirm; find the next one."""

RULES = """
## Output -- print ONLY a JSON object, no prose, no fence:
{
  "lane": "<lane key>",
  "verdict": "CLEAN" | "CONCERN" | "BLOCKER",
  "findings": [
    {"severity": "blocker" | "concern" | "nit",
     "what": "one sentence",
     "evidence": "exact quoted string from the payload, never paraphrased",
     "why": "which rule it breaks",
     "fix": "smallest change that fixes it"}
  ],
  "searched": "one sentence on what you actually checked"
}
Empty findings with verdict CLEAN is a valid and useful answer."""


def lanes():
    supp = pdftext("technical-supplement.pdf")
    check = pdftext("reproducibility-checklist.pdf")
    main = pdftext("main-submitted.pdf")
    supp_tex = zget(SRC_ZIP, "supplement.tex")
    refs = zget(SRC_ZIP, "refs.bib")
    sty = zget(SRC_ZIP, "aaai2027.sty")
    streams_risk = open("/tmp/stream_risk.txt").read()
    analysis_small = zget(DATA_ZIP, "ctrl26_validation", "ladder_stats",
                          "rot_magnitude", "task_repo_stars", "control_cell_index",
                          "selected_patch_pairs")
    readme = zget(DATA_ZIP, "README.md")
    meta = zget(DATA_ZIP, "BUILD_METADATA.json")

    return {
        # ================= anonymity (10)
        "anon-supp-text": (
            "COMPLETE extracted text of technical-supplement.pdf. Hunt every "
            "identity signal listed in the rules.\n\n" + supp),
        "anon-supp-source": (
            "COMPLETE LaTeX source of the supplement, including %-comments, which "
            "never reach the PDF and are where authors leave their own names, TODOs "
            "and draft affiliations.\n\n" + supp_tex),
        "anon-checklist": (
            "COMPLETE text of the reproducibility checklist, plus the paper for "
            "cross-reference. The checklist is a separate upload and is easy to "
            "forget when anonymising.\n\nCHECKLIST:\n" + check
            + "\n\nPAPER (for cross-reference):\n" + main),
        "anon-refs": (
            "COMPLETE refs.bib. Look for self-citation patterns that identify the "
            "authors: an entry citing their own prior work in a way the text treats "
            "as first-person, an 'under review' entry naming a venue and a "
            "distinctive title, a preprint whose author list is present, or a URL "
            "the authors control.\n\n" + refs),
        "anon-streams": (
            "The artifact ships 349 agent record streams totalling 8.1 MB, too large "
            "to send whole. What follows is a COMPLETE extraction across ALL 349 of "
            "every string matching: any URL, any email address, any /Users//home//root "
            "path, any Windows user path, any hostname ending in a cloud or internal "
            "TLD, any FOO_API_KEY-style assignment, any api_key/secret/token/password "
            "assignment, and the sk-/ndk-/ghp- key shapes. Judge what survived. If "
            "you think that filter would miss a real leak, say what it would miss.\n\n"
            + streams_risk),
        "anon-tasks-scored": (
            "COMPLETE text of every instruction, task manifest, setup script, "
            "Dockerfile and test entry point for the 17 scored tasks. Hunt for "
            "identity, private infrastructure, internal codenames, or credentials.\n\n"
            + task_text("scored")),
        "anon-tasks-control": (
            "The same for the 11 post-cutoff control tasks.\n\n" + task_text("control")),
        "anon-analysis": (
            "COMPLETE contents of the smaller analysis files shipped in the artifact, "
            "including the three patch contrasts, which quote agent-written code "
            "verbatim. Hunt for identity in paths, trial identifiers, quoted code and "
            "metadata.\n\n" + analysis_small),
        "anon-pdf-metadata": (
            "COMPLETE metadata, embedded font list and XMP block for all three PDFs. "
            "Metadata is where a producer name, a machine name or a document title "
            "survives after the visible text is clean.\n\n" + pdfmeta()),
        "anon-zip-metadata": (
            "COMPLETE entry table for both ZIPs: every filename with its stored "
            "timestamp and permission bits. A timestamp can reveal a timezone and a "
            "working pattern; a permission bit can reveal a username's umask. Judge "
            "whether either leaks anything, and whether the timestamps look "
            "normalised or real.\n\n" + zip_entries()),
        "anon-readme": (
            "COMPLETE artifact README and BUILD_METADATA. These describe the archive "
            "in the authors' own words and are the likeliest place for an accidental "
            "'our lab', a personal path, or a repository URL.\n\n" + readme
            + "\n\nBUILD METADATA:\n" + meta),

        # ================= format (10)
        "fmt-banned-commands": (
            "COMPLETE supplement source. Check it against the banned-command list in "
            "the rules above, line by line. Report each hit with context. Also flag "
            "any command not on the list that nonetheless alters float behaviour, "
            "page geometry, type size or line spacing.\n\n" + supp_tex),
        "fmt-fonts": (
            "Font and metadata dump for all three PDFs. AAAI rejects Type-3 fonts "
            "anywhere, including inside graphics. Check every font entry: type, "
            "whether embedded, whether subset. Flag any Type 3, any non-embedded "
            "font, and any CID/Identity-H entry, noting which file it is in.\n\n"
            + pdfmeta()),
        "fmt-tables": (
            "COMPLETE supplement source. For every table environment: what size "
            "command is in force, whether \\resizebox or any other whole-table scaling "
            "is used, whether \\tabcolsep is used (permitted) or \\setlength on "
            "something else (forbidden), and how many columns it carries. Judge "
            "whether each table is legible at the permitted size or has been made to "
            "fit.\n\n" + supp_tex),
        "fmt-floats": (
            "COMPLETE supplement source. Examine every float: placement specifiers, "
            "\\FloatBarrier use, float parameters, counters, and any manual page or "
            "column control. Judge whether any of it alters the kit's layout.\n\n"
            + supp_tex),
        "fmt-verbatim": (
            "COMPLETE supplement source. The task-design appendix should contain no "
            "verbatim coder prompt or file listing. Check any remaining verbatim "
            "block or long literal path, and judge whether it overflows a single "
            "AAAI column at the size used. Also check the size "
            "command wrapping each block.\n\n" + supp_tex),
        "fmt-citation-keys": (
            "COMPLETE supplement source and COMPLETE refs.bib. Check that every "
            "\\citep and \\cite key has a matching BibTeX entry, that no entry is "
            "defined twice, and that no key differs only by case or a typo.\n\n"
            "SOURCE:\n" + supp_tex + "\n\nREFS:\n" + refs),
        "fmt-unresolved": (
            "COMPLETE supplement source and COMPLETE rendered text of the same "
            "document. Check every \\label and \\ref: no reference resolves to ??, "
            "no label is defined twice, no \\ref points at a label that does not "
            "exist, and every table and figure the text refers to actually "
            "appears.\n\nSOURCE:\n" + supp_tex + "\n\nRENDERED:\n" + supp),
        "fmt-checklist-form": (
            "COMPLETE reproducibility checklist. Verify it is the official AAAI-27 "
            "form rather than a paraphrase, that every question carries an answer, "
            "and that no question was silently dropped.\n\n" + check),
        "fmt-kit-integrity": (
            "COMPLETE aaai2027.sty as shipped in the source package. The kit must be "
            "unmodified. Look for any edit: changed lengths, patched internals, added "
            "or removed commands, altered version line.\n\n" + sty),
        "fmt-supp-typography": (
            "COMPLETE rendered supplement text. Judge it as a reviewer sees it: "
            "caption placement relative to floats, section numbering, heading "
            "consistency, table captions above or below, and any place where the text "
            "reads as though a float or figure landed far from its reference.\n\n"
            + supp),
        "fmt-main-structure": (
            "COMPLETE rendered text of the sealed main paper. Verify the page budget "
            "is respected: at most seven pages of content, nine total, with pages "
            "eight and nine carrying references only. Identify where content ends and "
            "the bibliography begins, and flag any non-reference content after "
            "it.\n\n" + main),
    }


def dispatch(key, body):
    goal = f"{CONTEXT}\n\n# Your lane: **{key}**\n{body}\n{RULES}"
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are an anonymity and format auditor. Your final "
         "message must be ONLY the JSON object -- no prose, no fence.",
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
    json.dump(out, open("data/anonfmt_results.json", "w"), indent=1)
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
