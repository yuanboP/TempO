"""Re-code the F3/F4 assignments under a stricter boundary.

Author verification of ten codes found the F1 claim solid (all ten had demonstrably
read the mechanism) but one F3 miscoded: the agent's stated reason was
source-fidelity, not cost, and the protocol's own tie-break ("if two codes are
defensible, take the earlier one") should have put it at F2. The single F4 rests
on WRITE records whose content the coder cannot see, so the disappearance of the
stated intent is inferred from the outcome -- which the protocol forbids.

Both errors push mass from F2 into the later categories, so only F3 and F4 are
re-examined; F2 is already the conservative floor and is left alone.

Manifest: data/manifest_fcode_recheck.jsonl
Usage: python3 scripts/dispatch_fcode_recheck.py [--dry-run]
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api (nodus key is kindle-only)
BUNDLES = "data/fcode_bundles"
MANIFEST = "data/manifest_fcode_recheck.jsonl"

GOAL = """A previous coder labelled this trajectory F3 or F4. Both labels are
easy to over-assign, so your job is to confirm or reject that label under a
stricter reading. The agent produced a functionally CORRECT patch that exceeded
a hidden cost budget.

  F2 Connection failure. The agent read the code carrying the cost evidence, but
     the trace never relates it to the change. NO REASON is on record for the
     expensive choice. This is the default.
  F3 Judgment failure.  The trace registers that a COST is at stake and then
     discounts it. The stated reason must be about cost, workload, scale, or
     repeated work. A reason about style, API fidelity, matching an upstream
     source generation, minimality, or scope is NOT F3 -- if cost is never
     named, the agent never registered the constraint, and the code is F2.
  F4 Suppressed signal.  The agent explicitly commits to the CHEAP mechanism,
     and the trace itself later shows it not being done -- a visible reversal,
     a later record contradicting the plan, or a stated change of course. A
     bare write record is NOT evidence of abandonment: you cannot see its
     contents. If the only reason to believe the plan was dropped is that the
     final verdict is a cost gap, that is inference from the outcome, which is
     forbidden. Code F2 instead.

Read the whole record stream. Quote the exact words that register cost (for F3)
or that show the reversal (for F4). If you cannot quote them, the answer is F2.

Output ONLY this JSON (no prose, no code fence):
{"trial":"...",
 "code":"F2|F3|F4",
 "cost_named":true|false,
 "evidence_items":[<record indices>],
 "quote":"<the exact words, or empty if none>",
 "rationale":"<=2 sentences"}
Also save the same JSON as artifact fcoderecheck-<trial>.json."""


def dispatch(trial):
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a strict qualitative coder auditing another "
                           "coder's work. Default to F2 unless the quote exists. "
                           "Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", f"{BUNDLES}/{trial}.json"],
        capture_output=True, text=True, timeout=300)
    try:
        d = json.loads(r.stdout)
        return {"trial": trial, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"trial": trial, "error": (r.stdout + r.stderr)[-200:]}


if __name__ == "__main__":
    rows = [r for r in json.load(open("data/fcode.json"))["primary"]
            if r["code"] in ("F3", "F4") and r.get("model") != "Kimi-K3"]
    print(f"{len(rows)} F3/F4 codes to re-examine")
    if "--dry-run" in sys.argv:
        sys.exit()
    with ThreadPoolExecutor(8) as ex:
        out = list(ex.map(lambda r: dispatch(r["trial"]), rows))
    with open(MANIFEST, "w") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    print(f"dispatched {sum(1 for r in out if 'run_id' in r)}/{len(out)} -> {MANIFEST}")
