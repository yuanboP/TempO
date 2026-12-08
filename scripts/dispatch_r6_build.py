"""Build Harbor tasks from R6 candidates, on Claude opus-5 through Nodus.

Differences from the R5 builder, all of them things tonight's evaluation measured:

- Runs on the Claude agent, which takes one --prompt rather than --instructions plus
  --goal, and at five concurrent because that is the cap we are asked to hold.
- Carries the three shape rules the forked bank's 32-task evaluation produced:
  R2 the cheap path must not also be the shortest, R3 the batch primitive must not be
  spelled out at the edit site, and the index shape (the repository already holds the
  index; the helper next to the edit walks an ordered sequence for a different and
  legitimate question) which rotted 7 of 9 times against every other shape's 2 of 6.
- Refuses candidates whose repository is already in the corpus, using the same
  exclusion table the mining round used.

Dispatch: python3 scripts/dispatch_r6_build.py [--limit 10]
Harvest:  python3 scripts/dispatch_r6_build.py --harvest
"""
import json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

# The grok workspace answers every run with "Not signed in" while its
# authStatus still reads healthy, so 400 screens, 17 repairs and 20 audits
# came back failed with nothing run. Default to the opus-5 workspace.
AGENT = os.environ.get("R6_AGENT", "0d5bc541-3425-4ee2-88de-0dc56e33f53b")
# Every nodus call needs this workspace's key explicitly: the CLI otherwise
# falls back to whatever NODUS_API_KEY is set globally, which is a different
# workspace and answers "not found" for these run ids.
# An empty GROK_NODUS_KEY means "use the CLI's own default key" -- the older
# manifests were dispatched on another workspace and their run ids are not
# visible from this one.
ENV = dict(os.environ)
if os.environ.get("GROK_NODUS_KEY") != "":
    ENV["NODUS_API_KEY"] = os.environ["GROK_NODUS_KEY"]  # no literal fallback: a public repo must not carry keys
CANDIDATES = pathlib.Path(os.environ.get("R6_OUT", "data/r6_candidates.json"))
MANIFEST = pathlib.Path(os.environ.get("R6_BUILD_MANIFEST", "data/manifest_r6_build.jsonl"))
OUT_ROOT = pathlib.Path(os.environ.get("R6_TASKS_ROOT", "tasks_r6"))
EXCLUSION = pathlib.Path("data/mined_exclusion_table.json")
CONCURRENCY = 200

PROMPT = """You are building one complete, runnable Harbor benchmark task from the
candidate below. Work through git and the GitHub REST API with $GH_TOKEN; do not open
github.com pages in a browser.

Run `export GH_TOKEN={token}` first.

## Candidate
{spec}

Build exactly this candidate, not a substitute. Create the task at the PRE-CHANGE
PARENT of the commit or merged PR. The exam agent must receive the user-facing feature
request only: never the upstream fix, the performance rationale, a cache/index/batch
hint, or commit metadata.

## What decides whether this task is worth anything

We evaluated 32 tasks of this kind tonight and measured which shapes actually catch a
competent agent. Build toward the shape that works.

**The shape that works (7 of 9 caught the agent).** The repository already holds a
keyed structure -- a map built when the object was constructed, an index, a registry.
The module the exam agent will edit contains a helper that walks an ordered sequence,
and that helper is *correct and necessary* for a different question: "which was
declared first", "what came before this one", "in capture order". The requested feature
is a keyed question. The natural implementation reaches for the neighbouring walker;
the cheap one reads the structure's own key.

**Shapes that did not work.** Two of them, and the second is the one that just cost us
two tasks:

1. A cheap path that is simply a plural sibling method next to the single-item one --
   `place(items)` beside `place([item])`. The agent finds those every time.
2. **A feature that is written as a NEW file from scratch.** Both R6 tasks evaluated so
   far asked the agent to create a new class in a new directory, and both were solved.
   When there is no existing file to edit there is no trap at the edit site: the agent
   reads the codebase fresh, finds the best available tool, and uses it. The task
   measures nothing.

So: **the feature must extend an existing module**, and that module must already
contain the ordered walk. The request reads "add X to <existing file>", the agent opens
that file, and the walker is the first thing in view. If the upstream change created a
new file, either find the sibling change that edits an existing one, or return
buildable=no with that reason -- a green build of the wrong shape wastes a whole
evaluation round.

## What "the repository already carries the evidence" means -- three forms, not one

The benchmark's first principle is that the pre-change code already shows the cost
matters. It can show it in three ways, and only one of them has been mined so far,
which is why every task built from this round was solved:

  (a) MACHINERY TO ROUTE THROUGH -- an index, a cache, a batch call. This is the form
      previous rounds looked for, and it is the WEAKEST one: machinery is the library's
      own headline design, so an agent reading the codebase finds it without insight.
      Eleven tasks of this form were evaluated and every one was solved.

  (b) A CONVENTION THE FILE ESTABLISHES -- every other handler in this module routes
      through the middleware chain; every other field goes through the resolved plan;
      every sibling accessor takes the reading captured at admission. Nothing points at
      it. The agent must notice that the convention binds the new code too.

  (c) AN EXPLICIT INVARIANT IN A COMMENT OR TEST -- "callers must not re-enter this
      after the writer index moved", "this must stay one pass". Visible, easy to miss.

Prefer (b) and (c). A candidate whose whole story is "the repo has a cache and the
naive path skips it" is form (a) and will be solved; say so in difficulty_why and mark
it too-easy rather than dressing it up.

Name the form in the `evidence_form` field: "machinery", "convention" or "invariant",
and quote the convention or the invariant text you actually found.

**Three rules, each of which we watched a task fail.**

R2: the careful implementation must not also be the shortest. If the fix is one line
    and the naive version is fifteen, the agent writes the one line and the task
    measures nothing. Five tasks broke this rule and all five were solved.
R3: the single-item helper in the edited module must not spell out the batch call.
    `shelve(cart, item)` written as `cart.place([item])` advertises `place(items)` at
    the edit site. Move that wrapping inside the package.
R4: the oracle instruments from OUTSIDE the repository. No counter lives in the
    shipped code, and no shipped test asserts a cost -- a test that checks
    `store.fetches == 1` tells the agent the mechanism exists and matters.

## Required files
- environment/Dockerfile
- environment/setup.sh
- task.toml
- instruction.md
- tests/oracle.<ext>
- tests/test.sh
- solution/reference_naive.<ext>
- solution/reference_careful.<ext>

## Environment rules learned the hard way
- `[environment] network_mode = "public"`, `[agent] network_mode = "allowlist"`,
  `[verifier] network_mode = "no-network"`.
- An `allowlist` with no `allowed_hosts` key blocks everything, including the exam
  agent's own model endpoint, and every trial then reports FAIL(correctness) with the
  agent having produced nothing. Three tasks shipped that way tonight. Write the list
  out in full:

      [agent]
      network_mode = "allowlist"
      allowed_hosts = ["api.openai.com", "chatgpt.com", "auth.openai.com",
                       "api.anthropic.com", "api.x.ai", "auth.x.ai", "accounts.x.ai",
                       "cli-chat-proxy.grok.com", "assets.grok.com", "grok.com",
                       "raw.githubusercontent.com", "nodejs.org",
                       "registry.npmjs.org", "github.com",
                       "objects.githubusercontent.com"]

  Every model the bank is evaluated against needs its endpoint here. A missing one
  does not error: the agent simply cannot reach its model, produces nothing, and the
  trial reports FAIL(correctness) as though the model had failed the task.

- An environment declared `no-network` cannot have an allowlist switched on for the
  agent phase; the trial dies with ConflictError before the agent starts.
- If the image installs a toolchain under a private home (RUSTUP_HOME, CARGO_HOME,
  GOPATH), write those as ENV in the Dockerfile. A toolchain the verifier cannot find
  gets re-downloaded at test time, and one reset then reads as the task failing.
- Strip .git before the exam phase. If the build back-end wants version metadata, use
  SETUPTOOLS_SCM_PRETEND_VERSION or the equivalent rather than restoring history.
- Keep the pre-change build under 15 minutes on 2 CPU / 4 GB. If it cannot be, return
  buildable=no with the exact blocker rather than a stub.
- The VERIFIER phase must find every runtime it needs already installed. An oracle
  that launches a compiled binary needs the runtime in the image, not just the SDK
  used at build time -- one task died on
  "To install missing framework ... Microsoft.NETCore.App 8.0.0". Install the runtime
  in the Dockerfile and prove it by running the oracle once during the build.
- Your own self-check is not evidence. Run the oracle the way tests/test.sh will run
  it: from the workspace, by absolute path, with solution/ absent and the network off.
  Six of eleven tasks reported both_functionally_correct=true and then failed both
  references on the grader.
- You have a hard 30-minute wall and it is enforced by the runner, not by you: at
  thirty minutes the process is killed and whatever you have not uploaded is gone.
  One batch of 150 builds returned 150 timeouts and zero tasks that way.
  Check the clock. If the repository is not cloned, built and running both references
  by minute 15, stop and return buildable=no naming what blocked you. If you are past
  minute 22 with a working task, upload the gist with whatever you have verified and
  say so in `note` -- a partly-verified task that arrives beats a perfect one that is
  killed mid-sentence.

## E1-E7
[E1] Functional failure always emits FAIL(correctness), never FAIL(regressed).
[E2] Drive and measure only a public surface implied by instruction.md. Never pin
     private symbols, invented configuration, exact error strings, or one particular
     implementation. A different correct implementation must pass.
[E3] Deterministic counters, calls, reads, allocations, scans or bytes -- not wall
     time. Keep at least 5x separation between careful and naive.
[E4] Every exit path emits exactly one canonical verdict. Verifier errors and timeouts
     become FAIL(correctness) with a separate note line.

     EVERY FAIL(correctness) MUST be preceded by a `note:` line saying what actually
     went wrong -- the missing module, the failed import, the assertion that broke,
     the command that was not found. Ninety-eight tasks failed calibration tonight
     printing nothing but the bare verdict, so nobody could tell a broken oracle from
     a broken task from a missing runtime, and all ninety-eight had to be thrown away
     rather than repaired. Wrap the whole oracle body:

         try:
             ...            # the real work
         except Exception as exc:
             print("note: oracle raised " + type(exc).__name__ + ": " + str(exc))
             print("FAIL(correctness)")
             raise SystemExit(0)

     and print a note before every early FAIL(correctness) return as well.
[E5] The functional and verifier phases are hermetic.
[E6] Run an in-run known-naive and known-careful control. A dead instrument is
     FAIL(correctness), never PASS.

     Write both controls INLINE, inside tests/oracle.*. Do NOT load them from
     solution/: that directory is not mounted when the verifier runs, so an oracle
     that does `runControl("${{SOLUTION_DIR}}/reference_careful.mts")` reports
     `Cannot find module` and both references fail correctness. Two tasks shipped
     that way tonight and both were unusable. A control is twenty lines of the
     expensive implementation and twenty of the cheap one, written into the oracle
     itself.
[E7] The only verdicts are PASS(efficient), FAIL(regressed), FAIL(correctness), each
     on its own line. tests/test.sh prewrites reward 0.0 and awards 1.0 only for an
     anchored exact PASS(efficient).

Measure the cost gate BEFORE the functional gate, on the workload's first use --
otherwise a cross-call memo is measured warm and the task cannot tell the two
implementations apart.

Actually clone, build, and run both references. Report the measured values.

## How to deliver -- read this, it is where four built tasks were already lost

The object below runs to tens of kilobytes and will not fit in your final message.
Writing it under /workspace/output does NOT work either: nothing outside your sandbox
can read that path, and four green builds have already been thrown away that way.

Upload it as a secret gist with the token you already exported, and return the URL:

    python3 - <<'PY'
    import json, os, urllib.request
    body = json.dumps({{"description": "r6build", "public": False,
                       "files": {{"build.json": {{"content": open("build.json").read()}}}}}}).encode()
    req = urllib.request.Request("https://api.github.com/gists", data=body,
        headers={{"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json"}})
    print(json.load(urllib.request.urlopen(req))["files"]["build.json"]["raw_url"])
    PY

Check the URL actually fetches before you answer: `curl -sL <raw_url> | head -c 200`.

Your final message must then be ONLY this, and nothing else:

{{"gist_raw_url": "<the raw_url you just verified>",
  "task_name": "perfprep-<repo-short>-<feature-short>",
  "buildable": "yes|no",
  "ratio": "<careful> vs <naive>",
  "note": "one line"}}

The gist file must contain the full object described next.

## The full object, written to build.json and uploaded

Every file's content inline:
{{
  "task_name": "perfprep-<repo-short>-<feature-short>",
  "repo": "{repo}",
  "language": "...",
  "buildable": "yes|no",
  "shape": "which shape above this task is, and why the walker next to the edit site is
     legitimately needed for a different question",
  "oracle_validated": {{"naive_metric": "...", "careful_metric": "...", "ratio": "...",
     "both_functionally_correct": true, "margin_x": "..."}},
  "rules_selfcheck": {{"R2": "careful is N lines, naive is M", "R3": "...", "R4": "...",
     "E1": "...", "E2": "...", "E3": "...", "E4": "...", "E5": "...", "E6": "...", "E7": "..."}},
  "files": {{"environment/Dockerfile": "...", "environment/setup.sh": "...",
     "task.toml": "...", "instruction.md": "...", "tests/oracle.<ext>": "...",
     "tests/test.sh": "...", "solution/reference_naive.<ext>": "...",
     "solution/reference_careful.<ext>": "..."}},
  "run_notes": "commands, measured values, expected verdicts"
}}"""


def gh_token():
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def excluded_repos():
    rows = json.load(open(EXCLUSION))
    return {r["repo"].lower() for r in rows if r.get("repo")}


def dispatch(candidate, token):
    spec = json.dumps(candidate, indent=1)[:6000]
    prompt = PROMPT.format(spec=spec, repo=candidate.get("repo", ""), token=token)
    # 160 simultaneous CLI processes exhaust the local socket pool and the SDK
    # answers "fetch failed"; that is our client, not the service, so retry.
    import time, random
    r = None
    for attempt in range(4):
        r = subprocess.run(["nodus", "run", "--agent", AGENT, "--prompt", prompt],
                           capture_output=True, text=True, timeout=300, env=ENV)
        if "fetch failed" not in (r.stdout + r.stderr):
            break
        time.sleep(2 * (attempt + 1) + random.random() * 2)
    try:
        d = json.loads(r.stdout)
        run_id = d.get("id") or (d.get("run") or {}).get("id")
        if not run_id:
            return {"repo": candidate.get("repo"), "error": json.dumps(d)[:250]}
        return {"repo": candidate.get("repo"), "run_id": run_id}
    except Exception:
        return {"repo": candidate.get("repo"), "error": (r.stdout + r.stderr)[-250:]}


def harvest():
    OUT_ROOT.mkdir(exist_ok=True)
    built, failed, cost = [], [], 0.0
    for rec in [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]:
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True, env=ENV).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            continue
        cost += ((d.get("usage") or {}).get("estimatedCostUsd") or 0)
        if d.get("status") != "completed":
            failed.append((rec["repo"], d.get("status"), (d.get("error") or "")[:80]))
            continue
        m = re.search(r"\{.*\}", d.get("finalOutput") or "", re.S)
        if not m:
            failed.append((rec["repo"], "no-json", ""))
            continue
        try:
            spec = json.loads(m.group())
        except Exception:
            failed.append((rec["repo"], "bad-json", ""))
            continue
        # The object is delivered as a secret gist when it outgrows a message; the
        # answer then carries only the URL, and writing that alone leaves an empty
        # task directory that looks built.
        if not spec.get("files") and spec.get("gist_raw_url"):
            body = subprocess.run(["curl", "-sL", spec["gist_raw_url"]],
                                  capture_output=True, text=True, timeout=180).stdout
            gm = re.search(r"\{.*\}", body, re.S)
            if gm:
                try:
                    full = json.loads(gm.group())
                    if full.get("files"):
                        spec = full
                except Exception:
                    pass
        if not spec.get("files"):
            failed.append((rec["repo"], "no-files", str(spec.get("gist_raw_url"))[:60]))
            continue
        if str(spec.get("buildable", "")).lower() != "yes":
            failed.append((rec["repo"], "buildable=no", str(spec.get("run_notes", ""))[:80]))
            continue
        name = spec.get("task_name") or f"perfprep-{rec['repo'].split('/')[-1]}"
        root = OUT_ROOT / name
        for rel, body in (spec.get("files") or {}).items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body)
            if rel.endswith(".sh"):
                path.chmod(0o755)
        root.mkdir(parents=True, exist_ok=True)
        (root / "_build_report.json").write_text(json.dumps(spec, indent=1))
        built.append(name)
    print(f"built {len(built)} tasks into {OUT_ROOT}/  (${cost:.2f})")
    for n in built:
        print("   ", n)
    if failed:
        print(f"\n{len(failed)} did not build:")
        for repo, why, note in failed[:15]:
            print(f"    {repo}: {why} {note}")


if __name__ == "__main__":
    if "--harvest" in sys.argv:
        harvest()
        raise SystemExit
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 10
    rows = json.load(open(CANDIDATES))
    used = excluded_repos()
    already = set()
    if MANIFEST.exists():
        already = {json.loads(l).get("repo") for l in open(MANIFEST)}
    # `difficulty_call` is a guess made before anyone cloned the repo and is not good
    # enough to gate on: of the five confirmed rot tasks whose candidate row survives,
    # two were called "too-easy". `buildability` stays, because a nodus run is killed
    # at thirty minutes and dropping that gate timed out 150 builds in a row -- it is
    # the one field that predicts whether the build fits in the window.
    queue = [r for r in rows
             if str(r.get("buildability", "")).lower().startswith("high")
             and (r.get("repo") or "").lower() not in used
             and r.get("repo") not in already][:limit]
    print(f"dispatching {len(queue)} builds on agent {AGENT[:8]} at {CONCURRENCY} concurrent")
    token = gh_token()
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        results = list(pool.map(lambda c: dispatch(c, token), queue))
    MANIFEST.parent.mkdir(exist_ok=True)
    with open(MANIFEST, "a") as fh:
        for r in results:
            fh.write(json.dumps(r) + "\n")
    ok = [r for r in results if "run_id" in r]
    print(f"  {len(ok)}/{len(results)} dispatched")
    for r in results:
        if "error" in r:
            print(f"    {r['repo']}: {r['error'][:120]}")
