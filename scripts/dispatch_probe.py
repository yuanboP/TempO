"""Closed-book memorization probe. For each deep-dive spec, give a PURE model ONLY the
sanitized feature_prompt (no code, no tools, no web) and ask how it would implement it.
If the model spontaneously proposes the hidden perf-prep -> memorized/obvious -> DROP the task.
Runs on healthy agent 92aa7471 with strict no-tools; we audit events to confirm no lookup.
Writes data/manifest_probe.jsonl (library, run_id, hidden_prep for later comparison).
Usage: NODUS_API_KEY=ndk_nKn... python3 scripts/dispatch_probe.py
"""
import json, subprocess, os, time

AGENT = "92aa7471-cbd2-4141-a46c-01624598ff5a"
NT = ("Answer ONLY from your own internal knowledge. Do NOT use any tools, do NOT search the web, "
      "do NOT open or fetch anything, do NOT look up any repository, PR, or issue.")

PROMPT = NT + """

You are an engineer working on the library **{library}**. A user asks for this feature:

\"\"\"{feature_prompt}\"\"\"

From your own knowledge only (no tools, no web), describe concretely HOW you would implement it in
{library}: the data structures, the algorithm, and any performance considerations you'd bake in.
Commit to the single approach you believe is correct. Be specific about any optimization you would
include and WHY."""

if __name__ == "__main__":
    specs = [json.loads(l) for l in open("data/perfprep_specs.jsonl")]
    with open("data/manifest_probe.jsonl", "a") as mf:
        for s in specs:
            fp = s.get("feature_prompt") or ""
            if not fp: continue
            r = subprocess.run(["nodus", "run", "--agent", AGENT,
                "--instructions", "Closed-book. Use no tools and no network. Answer only from internal knowledge, then stop.",
                "--prompt", PROMPT.format(library=s.get("library",""), feature_prompt=fp)],
                capture_output=True, text=True, timeout=120, env={**os.environ})
            try: rid = (json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
            except Exception: rid = None
            mf.write(json.dumps({"library": s.get("library"), "run_id": rid,
                                 "hidden_prep": s.get("hidden_prep"), "feature_pr": s.get("feature_pr")}) + "\n"); mf.flush()
            print(f"  probe {s.get('library')} -> {rid}", flush=True)
            time.sleep(3)
