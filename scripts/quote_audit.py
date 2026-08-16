"""Demote codes that cite evidence the trajectory does not contain.

Two ways a code can be unevidenced: its decisive quote is not in the record
stream, or it cites record indices beyond the end of it. The second caught an
F1 citing records 115 and 124 of a 62-record trajectory.

Both codings promote out of a default category only on a quotable statement:
F2 -> F3/F4 needs a cost statement, P3 -> P1/P2/P4 needs cost reasoning. That
makes the quote load-bearing, and a coder that reconstructs one from context
rather than copying it has promoted without evidence.

So every promoted code is checked by searching the record stream for its own
quote. Verbatim or near-verbatim (the first 45 characters, which tolerates a
coder trimming or joining lines) is accepted; anything else is demoted to the
default. Truncation was ruled out first: none of the failures are explained by
the bundle's per-record character cap.

Every demotion moves mass INTO the default category, so this can only make the
headline claims more conservative.

Writes data/quote_audit.json; the table scripts apply it.
Usage: python3 scripts/quote_audit.py
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, "scripts")
from stage_prep import records

BUNDLES = "data/fcode_bundles"
JOBS = {("data/fcode.json", "F2"): ("F1", "F3", "F4"),
        ("data/pcode.json", "P3"): ("P1", "P2", "P4")}


def norm(s):
    return re.sub(r"\W+", " ", s or "").strip().lower()


def full_stream(trial_path):
    for f in sorted((f for f in glob.glob(trial_path + "/agent/*") if os.path.isfile(f)),
                    key=os.path.getsize, reverse=True):
        try:
            rec = records(f)
        except Exception:
            continue
        if rec:
            return norm(" ".join(str(x) for x in rec))
    return ""


def main():
    index = {os.path.basename(r["trial_path"]): r
             for r in json.load(open("data/canonical_cell_index.json"))}
    out = {}
    tally = {}
    for (src, default), promoted in JOBS.items():
        rows = json.load(open(src))["primary"]
        kept = demoted = 0
        for r in rows:
            if r["code"] not in promoted:
                continue
            q = norm(r.get("quote"))
            hay = ""
            try:
                hay = norm(json.load(open(f"{BUNDLES}/{r['trial']}.json"))["records"])
            except OSError:
                pass
            # a code citing records the bundle does not contain cannot have
            # been read off the trace, whatever its quote says
            n_rec = 0
            try:
                n_rec = json.load(open(f"{BUNDLES}/{r['trial']}.json"))["n_records"]
            except OSError:
                pass
            cites = [i for i in (r.get("evidence_items") or []) if isinstance(i, int)]
            if n_rec and cites and max(cites) >= n_rec:
                out[r["trial"]] = {"from": r["code"], "to": default,
                                   "reason": f"cites record {max(cites)} of {n_rec}"}
                demoted += 1
                continue
            # F1 asserts absence, so it has no quote to verify; the citation
            # check above is the whole test for it
            if r["code"] == "F1":
                kept += 1
                continue
            ok = len(q) >= 25 and (q[:90] in hay or q[:45] in hay)
            if not ok and index.get(r["trial"]):
                full = full_stream(index[r["trial"]]["trial_path"])
                ok = len(q) >= 25 and (q[:90] in full or q[:45] in full)
            if ok:
                kept += 1
            else:
                demoted += 1
                out[r["trial"]] = {"from": r["code"], "to": default,
                                   "reason": "decisive quote not found in the record stream"}
        print(f"{src}: {kept} promoted codes verified, {demoted} demoted to {default}")
        tally[default[0]] = (kept + demoted, kept, demoted)
    json.dump(out, open("data/quote_audit.json", "w"), indent=1)
    print(f"wrote data/quote_audit.json ({len(out)} demotions)")

    # The supplement stated this breakdown in prose and drifted: it claimed 35
    # promoted P-codes with five unlocatable, against an actual 33 and six, and its
    # sub-counts summed past the total (30 found + 9 + 5 > 35). Prose is where a
    # number goes to rot, so emit the four counts as macros instead.
    macros = {"NQuoteP": str(tally["P"][0]), "NQuotePOK": str(tally["P"][1]),
              "NQuotePDemoted": str(tally["P"][2]),
              "NQuoteF": str(tally["F"][0]), "NQuoteFOK": str(tally["F"][1]),
              "NQuoteFDemoted": str(tally["F"][2])}
    print("\nmacros:")
    for k, v in macros.items():
        print(f"  \\newcommand{{\\{k}}}{{{v}}}")

    if "--check" in sys.argv:
        text = open("paper/aaai-v9-strictframe/numbers.tex").read()
        bad = []
        for k, v in macros.items():
            m = re.search(r"\\newcommand\{\\" + k + r"\}\{([^}]*)\}", text)
            if not m:
                bad.append((k, "absent", v))
            elif m.group(1) != v:
                bad.append((k, m.group(1), v))
        print("\nDRIFT vs numbers.tex:",
              "none" if not bad else "\n  " + "\n  ".join(
                  f"\\{k}: paper {h!r} != data {w!r}" for k, h, w in bad))
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
