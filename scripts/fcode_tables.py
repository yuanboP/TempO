"""Emit the F1-F4 macros and a legacy audit table from data/fcode.json.

Writes output/legacy_supplement_generated_fcode.tex and prints the
macros for numbers.tex; --check compares them against numbers.tex.

Usage: python3 scripts/fcode_tables.py [--check]
"""
import collections
import json
import re
import sys

SRC = "data/fcode.json"
# Empty on purpose. kimi-code writes an OpenAI chat log that payload_text had no
# branch for, so records() fell back to splitting the file on newlines that also
# occur inside tool output: 47 characters per "record" against 194-511 elsewhere,
# and coders saw build noise instead of the agent's reads and edits, returning
# F1 on 8 of 15. stage_prep.py now parses that format and Kimi's records are
# 414-542 characters, so the harness is coded like any other.
UNCODEABLE_HARNESS = set()
# The five available Kimi blind codes were produced before the dedicated Kimi
# log reader and therefore are not like-for-like reliability observations.
RELIABILITY_EXCLUDED_HARNESS = {"Kimi-K3"}
OUT = "output/legacy_supplement_generated_fcode.tex"
MACROS = "paper/aaai-v9-strictframe/numbers.tex"
CODES = ("F1", "F2", "F3", "F4")
SHORT = {"GPT-5.6 Sol": "GPT-5.6 Sol", "GPT-5.6 Terra": "GPT-5.6 Terra",
         "GPT-5.6 Luna": "GPT-5.6 Luna", "Claude Fable 5": "Claude Fable 5",
         "Claude Opus 5": "Claude Opus 5", "Claude Sonnet 5": "Claude Sonnet 5",
         "Kimi-K3": "Kimi-K3", "Grok-4.5": "Grok-4.5"}


def kappa(a, b, both):
    po = sum(1 for t in both if a[t]["code"] == b[t]["code"]) / len(both)
    pe = sum((sum(1 for t in both if a[t]["code"] == c) / len(both)) *
             (sum(1 for t in both if b[t]["code"] == c) / len(both)) for c in CODES)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def main():
    d = json.load(open(SRC))
    # Author verification of ten codes found F3 over-assigned: a reason about
    # style or upstream fidelity is not the trace registering a COST, and the
    # single F4 rested on write records whose contents the coder cannot see.
    # data/fcode_recheck.json re-examines every F3/F4 under a boundary that
    # demands a quotable cost statement; 19 of 21 moved to F2. F2 was already
    # the conservative floor and is not re-examined.
    try:
        recheck = json.load(open("data/fcode_recheck.json"))
    except OSError:
        recheck = {}
    for r in d["primary"]:
        if r["trial"] in recheck:
            r["code"] = recheck[r["trial"]]["code"]
    # a promoted code whose decisive quote is not in the record stream was
    # promoted without evidence; scripts/quote_audit.py demotes it
    try:
        audit = json.load(open("data/quote_audit.json"))
    except OSError:
        audit = {}
    for r in d["primary"]:
        if r["trial"] in audit and r["code"] == audit[r["trial"]]["from"]:
            r["code"] = audit[r["trial"]]["to"]
    A = {r["trial"]: r for r in d["primary"]
         if r.get("model") not in UNCODEABLE_HARNESS}
    B = {r["trial"]: r for r in d["second"]
         if r.get("model") not in RELIABILITY_EXCLUDED_HARNESS}
    dropped = len(d["primary"]) - len(A)
    n = len(A)
    dist = collections.Counter(r["code"] for r in A.values())
    seen = round(100 * (n - dist["F1"]) / n)
    vals = {
        "NFcode": str(n),
        # the paper states these two directly, so they are guarded here rather
        # than hand-maintained: reached = anything not coded F1, unconnected = F2
        "NFcodeReached": str(n - dist["F1"]),
        "NFcodeUnconnected": str(dist["F2"]),
        "NFcodeReached": str(n - dist["F1"]),
        "NFcodeUnconnected": str(dist["F2"]),
        "NFcodeAccepted": str(dist["F3"]),
        "FcodeSeen": f"{seen}\\%",
        "FcodeTwo": f"{round(100*dist['F2']/n)}\\%",
        "FcodeThree": f"{round(100*dist['F3']/n)}\\%",
        "FcodeOne": str(dist["F1"]),
    }
    both = [t for t in A if t in B]
    if both:
        # Compare the two passes LIKE FOR LIKE. A's F3/F4 were re-examined under
        # the strict cost-quote boundary and B's were not, so scoring A-after-
        # recheck against B mixes two protocols and reports a kappa of 0.14 that
        # measures the protocol change, not coder disagreement.
        pre = {r["trial"]: r for r in json.load(open(SRC))["primary"]
               if r.get("model") not in UNCODEABLE_HARNESS}
        po, k = kappa(pre, B, both)
        # The decision-relevant split is retrieval vs everything after it; the
        # four-way figure also charges for F2/F3 boundary calls that the paper
        # makes no claim about.
        split = sum(1 for t in both
                    if (pre[t]["code"] == "F1") == (B[t]["code"] == "F1"))
        vals["FcodeKappa"] = f"{k:.2f}"
        vals["FcodeAgree"] = f"{round(100*po)}\\%"
        vals["FcodeSplitAgree"] = f"{round(100*split/len(both))}\\%"
        vals["NFcodeDouble"] = str(len(both))

    bym = collections.defaultdict(collections.Counter)
    for r in A.values():
        bym[r.get("model", "?")][r["code"]] += 1
    lines = ["% Generated by scripts/fcode_tables.py; do not edit.",
             r"\begin{table}[t]", r"\centering\small",
             r"\begin{tabular}{lrrrrr}", r"\toprule",
             r"Model & $N$ & F1 & F2 & F3 & F4 \\", r"\midrule"]
    for m in sorted(bym, key=lambda x: -sum(bym[x].values())):
        c = bym[m]
        t = sum(c.values())
        cells = " & ".join(str(c[k]) for k in CODES)
        lines.append(f"{SHORT.get(m, m)} & {t} & {cells} \\\\")
    tot = collections.Counter()
    for c in bym.values():
        tot.update(c)
    lines += [r"\midrule",
              "All & %d & %s \\\\" % (n, " & ".join(str(tot[k]) for k in CODES)),
              r"\bottomrule", r"\end{tabular}",
              r"\caption{Failure stage for every cost-gap trajectory in the scored",
              r"grid. F1 is retrieval failure; F2--F4 are failures after the",
              r"evidence was in context. The independent identifier check covers",
              r"94 trace/reference pairs and finds the mechanism in context in",
              r"all 94.}",
              r"\label{tab:supp-fcode}", r"\end{table}", ""]
    open(OUT, "w").write("\n".join(lines))
    print(f"wrote {OUT}  ({n} trajectories, {len(bym)} models; "
          f"{dropped} excluded as uncodeable)")
    for k, v in vals.items():
        print(f"  \\newcommand{{\\{k}}}{{{v}}}")

    if "--check" in sys.argv:
        text = open(MACROS).read()
        bad = []
        for k, v in vals.items():
            m = re.search(r"\\newcommand\{\\" + k + r"\}\{([^}]*)\}", text)
            if not m or m.group(1) != v:
                bad.append((k, m.group(1) if m else "absent", v))
        print("\nDRIFT vs numbers.tex:",
              "none" if not bad else "\n  " + "\n  ".join(
                  f"\\{k}: paper {h!r} != data {w!r}" for k, h, w in bad))
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
