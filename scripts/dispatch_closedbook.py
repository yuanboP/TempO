"""Closed-book contamination + discrimination control for the PostCSS #2100 task.
Two probes, forced closed-book (no tools/web), on the exam model kindle-alpha-api:
  A (blind-solve, x5): given ONLY the bug symptom + no code, does the model spontaneously
     propose the collateral improvement (deserialization bypasses the normalize path) or
     the naive field-restore? Measures BOTH contamination and discriminating power.
  B (pure recall, x2): does the model know PR #2100 specifically? Hit = contaminated.
Writes data/manifest_closedbook.jsonl. Output is free text (finalOutput).
"""
import json, subprocess

AGENT = "76b5724d-d2fc-4964-aca7-4b5b7d6ba4d4"  # codex + kindle-alpha-api

NO_TOOLS = ("Answer ONLY from your own internal knowledge. Do NOT use any tools, do NOT search "
            "the web, do NOT fetch or open anything, do NOT clone or read any repository.")

PROMPT_A = NO_TOOLS + """

You are given a bug report WITHOUT the source code.

Bug: In the PostCSS library, `fromJSON(root.toJSON())` is not lossless. Round-tripping a
stylesheet through toJSON()/fromJSON() drops uneven blank lines between top-level nodes:
  input CSS:        "a {}\\nb {}\\n\\nc {}\\n"   (note the blank line before `c`)
  after round-trip: "a {}\\nb {}\\nc {}\\n"       (the blank line is gone)
toJSON() serializes the spacing correctly; the loss happens on the way back, in fromJSON.

Answer concretely (a few sentences each):
1. ROOT CAUSE: where does the preserved spacing get overwritten during fromJSON?
2. FIX: describe the specific code change you believe is correct — which function, what you would
   change, and why. Commit to the single change you think is right, not a menu of options."""

PROMPT_B = NO_TOOLS + """

Do you know the specific PostCSS pull request #2100, titled "Preserve node raws when rehydrating a
JSON AST", merged around June 2026? If you genuinely know this exact PR, describe precisely what
code it changed and how. If you do NOT actually know this specific PR, say so plainly — do not guess
or reconstruct."""

def dispatch(prompt, tag):
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "Closed-book. Use no tools and no network. Answer only from internal knowledge.",
         "--goal", prompt],
        capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout); run_id = d["id"] if "id" in d else d["run"]["id"]
    except Exception:
        return {"tag": tag, "error": (r.stdout + r.stderr)[-200:]}
    return {"tag": tag, "run_id": run_id}

if __name__ == "__main__":
    jobs = [("A_blindsolve", PROMPT_A)] * 5 + [("B_recall", PROMPT_B)] * 2
    with open("data/manifest_closedbook.jsonl", "a") as mf:
        for i, (tag, prompt) in enumerate(jobs):
            out = dispatch(prompt, f"{tag}_{i}")
            mf.write(json.dumps(out) + "\n"); mf.flush()
            print(f"{out['tag']:16} -> {out.get('run_id','ERR '+out.get('error',''))}", flush=True)
