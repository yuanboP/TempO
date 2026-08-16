# Nodus Runtime — Feedback from a heavy user (benchmark mining/build project)

Context: used nodus runtime agents for ~2 weeks to mine, review, build, and audit
~hundreds of benchmark tasks (fan-outs of 5–52 concurrent agents per batch). Ended up
with **~60 `dispatch_*.py` + ~30 `harvest_*.py` script pairs** — that boilerplate count
is itself the strongest signal of what's missing. Ranked by how much pain each caused.

## P0 — Response schema is inconsistent (biggest papercut)
Every dispatch script has defensive `run_id` extraction because the shape varies:
```python
rid = d.get("id") or d["run"]["id"]        # one script
rid = (d.get("run") or d).get("id")        # another script
```
Sometimes the run object is top-level `{id,...}`, sometimes wrapped `{run:{id,...}}`.
**Ask:** one stable envelope for every command (`{data, error, meta}`), `id` always in
the same place. This alone would delete a line of guesswork from every integration.

## P0 — No batch/job primitive → forced to hand-roll fan-out + harvest every time
`nodus run` is single-shot and blocking, so every batch became: ThreadPoolExecutor over
N `subprocess.run(["nodus","run",...])`, write run_ids to a manifest.jsonl, then a
SEPARATE harvest script that re-reads the manifest, polls each run, downloads artifacts.
**Ask:**
- A native **batch/job** object: submit M goals → get one `job_id` → poll `job status`
  → `job results` returns all outputs. Idempotent submit (dedupe key) so re-running a
  partially-done batch skips finished items.
- An **SDK** (`pip install nodus`) with `nodus.run(...)`/`nodus.batch(...)` returning
  typed objects, so users stop shelling out to the CLI and regex-parsing stdout.

## P0 — Runs time out and there's no first-class retry/resume
There's literally a `redispatch_timedout.py` in this repo and dispatch timeouts range
120–300s (blocking the caller the whole time). Long agent runs routinely hit the CLI
timeout, leaving orphaned/unknown-state runs.
**Ask:** async submit (return immediately with id), server-side execution, poll/webhook
for completion. Per-run `status` must distinguish `queued|running|succeeded|failed|timed_out`
unambiguously, and support `nodus run resume/retry <id>`.

## P1 — Artifact/output retrieval is confusing (the "stub" trap)
New buildtask format made **each file a separate artifact**, and the files written into
`/workspace/output/` were **stubs/pointers** — the real content lived in run ARTIFACTS,
retrievable only via `a.get("path")`→ download each with `nodus runs artifact --run --artifact`
→ an R2 URL. We lost time discovering that outputs weren't where the agent "wrote" them.
**Ask:**
- `nodus runs artifacts <id> --download-all --to <dir>` (one call, all files, real content).
- Make it obvious in `run get` whether `output` is inline or a pointer; never silently
  return a stub that looks like the file.

## P1 — `--goal` input is fragile with special chars
Passing goals containing backslashes/control chars/JSON caused
`unsupported Unicode escape sequence` failures (20/24 runs died once). Workaround was to
embed the material in a per-trial goal FILE instead of `--goal`.
**Ask:** accept goal via `--goal-file`, `--goal-stdin`, or base64 (`--goal-b64`) as
first-class, documented inputs; stop putting large/structured prompts through shell-arg
JSON escaping.

## P1 — Network isolation is opt-in / leaky (a correctness hazard for evals)
Agents could reach GitHub/the web (curl, and provider-side web_search) even when we
intended an airgap — this silently contaminated results (agents copied upstream fixes).
We had to explicitly disable web_search and rely on task-level allowlists.
**Ask:** egress **default-deny** with an explicit `--allow-host` allowlist; a single
`--no-network` that provably blocks BOTH container egress AND provider-side tools
(web_search/browser). Print the effective network policy in the run header so it's auditable.

## P2 — Observability: run status & reasoning are hard to see
Getting "is it running / what did it do / why did it fail" required downloading raw logs
and grepping. Some models' reasoning was readable (plaintext), some encrypted/empty.
**Ask:** `nodus run watch <id>` (live status + last action), structured
`run get --json` with turn count / tool calls / terminal state / token usage, and a stable
place for the final message vs intermediate logs.

## P2 — Model access ergonomics
Key was scoped to exactly one model; any other model 401'd. That's fine as a policy, but
the failure was a silent empty run that looked like a task FAIL, not an auth error.
**Ask:** fail fast and loud on model-not-permitted (clear error, non-zero exit), never
produce a "successful" empty run. Also expose which models a key may use (`nodus models`).

## What worked well (keep it)
- Fan-out of many concurrent agents was genuinely fast and reliable once submitted.
- Per-file artifacts (once understood) are clean for downstream tooling.
- The runtime handled real dev work (git/node/python/network) inside the sandbox well.

## One-line summary
The runtime is capable; the **integration surface** is the pain — give us a batch/job
object + SDK + stable schema + one-call artifact download + robust goal input + default-deny
network, and 90 lines of dispatch/harvest boilerplate per experiment collapses to ~10.
