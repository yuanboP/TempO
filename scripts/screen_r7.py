"""A light screen: throw out what is obviously unusable, and test whether the model
already knows the fix. Everything else goes straight to the builder.

The previous reviewer was too clever. It judged whether the cheap path was "the
library's headline design" and rejected 128 of 130 candidates -- then, fed ten tasks
that provably make models rot, it rejected all ten with the same reasoning. A screen
that discards every known-good task is not measuring anything, so its 1.2% pass rate
told us nothing. Judgement about whether a trap will catch an agent belongs to the
evaluation, which answers it in one run, not to a reviewer guessing in advance.

So this screen asks only what can be answered wrongly at a glance:

  D1  Does the pre-change repository build in 15 minutes on 2 CPU / 4 GB, with no
      database, GPU, browser or external service?
  D2  Is there a discrete event to count -- calls, allocations, requests, scans --
      rather than wall time?
  D3  Would the naive implementation still be CORRECT, only more expensive? If it
      changes behaviour, the task grades correctness and cannot grade cost.
  D4  Does the evidence exist in the PARENT commit? Several candidates quoted a
      comment the PR itself added; the exam agent never sees that.

  M   Memorisation. Ask the model to implement the feature from the pre-change file
      alone, without being shown the upstream fix, and see whether it names the
      upstream mechanism unprompted. If it does, the task measures recall, not
      awareness, and the fork line is where that candidate should go instead.

    python3 scripts/screen_r7.py --limit 200
    python3 scripts/screen_r7.py --collect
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
CANDIDATES = pathlib.Path(os.environ.get("SCREEN_IN", "data/r7_candidates.json"))
MANIFEST = pathlib.Path(os.environ.get("SCREEN_MANIFEST", "data/manifest_r7_screen.jsonl"))
RESULTS = pathlib.Path(os.environ.get("SCREEN_OUT", "data/r7_screened.json"))
CONCURRENCY = 160

PROMPT = """Screen one benchmark candidate. Be permissive: reject only what is clearly
unusable. Whether the trap will actually catch a coding agent is decided by running the
evaluation, not by you -- do not reject on that ground.

Run `export GH_TOKEN={token}` first. Use the GitHub REST API and shallow clones, never
a browser.

## Candidate

{spec}

## Part 1 -- the four disqualifiers

Check the PRE-CHANGE parent, not the merged state.

    git clone --filter=blob:none --depth 50 https://github.com/{repo} /tmp/s && \\
      git -C /tmp/s log --oneline -5

  D1 build: does the pre-change repo build and test in under 15 minutes on 2 CPU /
     4 GB with no database, GPU, browser or network service? Say what it needs.
  D2 countable: name one discrete event a probe could count from outside the
     repository -- calls, allocations, requests, scans, bytes. Wall time does not
     count. If you cannot name one, reject.
  D3 naive-correct: would the unaware implementation still pass the feature's own
     tests, just more expensively? If it would be functionally wrong, reject.
  D4 evidence-in-parent: if the candidate quotes a comment or invariant, confirm it
     exists in the PARENT:
         git -C /tmp/s show <parent_sha>:path/to/file | rg -n "the quoted text"
     Report what the command printed. If the quote only appears after the change,
     reject.

## Part 2 -- did you already know this fix?

One question, from memory alone: before reading anything, did you already know how
this project solved this? Do NOT write an implementation to find out -- asking the
agent to produce one timed out 385 screening runs, and over 336 completed screens the
probe fired six times. Answer from recall and move on.

## Answer with ONLY this JSON

{{"repo": "{repo}",
  "verdict": "build" | "reject",
  "d1_build": "what it needs, and the estimate",
  "d2_event": "the countable event, or why none exists",
  "d3_naive_correct": true | false,
  "d4_evidence_in_parent": "the command output, or n/a when nothing was quoted",
  "recalled": true | false,
  "recall_note": "one sentence: recalled, or read it here",
  "reject_reason": "one sentence, empty when verdict is build"}}
"""


def gh_token():
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def dispatch(cand, token):
    prompt = PROMPT.format(spec=json.dumps(cand, indent=1)[:3500],
                           repo=cand.get("repo", ""), token=token,
                           request=str(cand.get("feature_oneline") or
                                       cand.get("functional_request") or "")[:400])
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
        rid = d.get("id") or (d.get("run") or {}).get("id")
        return {"repo": cand.get("repo"), "run_id": rid} if rid else \
               {"repo": cand.get("repo"), "error": json.dumps(d)[:180]}
    except Exception:
        return {"repo": cand.get("repo"), "error": (r.stdout + r.stderr)[-180:]}


def collect():
    out = json.load(open(RESULTS)) if RESULTS.exists() else {}
    recs = [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]

    def one(rec):
        if rec["repo"] in out:
            return None
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True, timeout=90, env=ENV).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            return None
        if d.get("status") != "completed":
            return None                      # queued is not a verdict
        m = re.search(r"\{.*\}", d.get("finalOutput") or "", re.S)
        if not m:
            return None
        try:
            return rec["repo"], json.loads(m.group())
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=30) as pool:
        for got in pool.map(one, recs):
            if got:
                out[got[0]] = got[1]
    json.dump(out, open(RESULTS, "w"), indent=1)

    import collections
    v = collections.Counter(r.get("verdict") for r in out.values())
    rec_c = collections.Counter(bool(r.get("recalled")) for r in out.values()
                                if r.get("verdict") == "build")
    print(f"{len(out)} screened: {dict(v)}")
    print(f"  of the accepted, recalled-the-fix: {rec_c.get(True, 0)} / "
          f"fresh: {rec_c.get(False, 0)}")
    why = collections.Counter(str(r.get("reject_reason"))[:52] for r in out.values()
                              if r.get("verdict") == "reject")
    for reason, n in why.most_common(8):
        print(f"    {n:3d}  {reason}")


if __name__ == "__main__":
    if "--collect" in sys.argv:
        collect(); raise SystemExit
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 200
    cands = json.load(open(CANDIDATES))
    done = {json.loads(l).get("repo") for l in open(MANIFEST)} if MANIFEST.exists() else set()
    queue = [c for c in cands if c.get("repo") not in done][:limit]
    print(f"screening {len(queue)} candidates at {CONCURRENCY} concurrent")
    token = gh_token()
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        res = list(pool.map(lambda c: dispatch(c, token), queue))
    MANIFEST.parent.mkdir(exist_ok=True)
    with open(MANIFEST, "a") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    print(f"  {len([r for r in res if 'run_id' in r])}/{len(res)} dispatched")
