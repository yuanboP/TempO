"""Make every oracle print what it measured, at the point it decides.

Sixty-four cells of the model matrix recorded a bare `FAIL(regressed)` -- sixteen
bytes, no candidate value, no controls, no threshold -- while all three numbers sat in
local variables one line above the call. A verdict like that cannot be reviewed: the
only way to find out what it measured is to run it again. Two of the defects already
caught in this benchmark, a budget set too tight and a cost gate that could never
fire, were caught precisely because those numbers were printed.

183 oracles across twelve languages still call their verdict helper with no note. The
variable holding the candidate value is named differently in every one of them, so
this cannot be a regex; each file needs reading. That is what the agent is for.

Nothing about the decision may change. Same gate, same threshold, same controls, same
verdict on the same input -- only the message gains the numbers.

    python3 scripts/repair_bare_verdicts.py --limit 60
    python3 scripts/repair_bare_verdicts.py --collect
"""
import glob, json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGENT = os.environ.get("R6_AGENT", "0d5bc541-3425-4ee2-88de-0dc56e33f53b")
ENV = dict(os.environ)
if os.environ.get("GROK_NODUS_KEY"):
    ENV["NODUS_API_KEY"] = os.environ["GROK_NODUS_KEY"]
MANIFEST = pathlib.Path(os.environ.get("BARE_MANIFEST", "data/manifest_bare_verdict.jsonl"))
# Every task root, not a hand-listed few: the 118 proven-bare tasks are spread over
# tasks_r3_fixed, tasks_r4_final, tasks_r5 and tasks_r6 as well, and naming five roots
# by hand silently covered only 44 of them.
ROOTS = (os.environ["BARE_ROOTS"].split(",") if os.environ.get("BARE_ROOTS")
         else sorted(d for d in glob.glob("tasks*")
                     if os.path.isdir(d)
                     # scratch copies made for one calibration round are not the
                     # source of anything; fixing one there fixes nothing.
                     and not re.search(r"_(cal|gap\d*|fresh|dbg|recal|ev\d+|n\d+|orc|fix\d*)$", d)))
CONCURRENCY = 30

BARE = re.compile(
    r'fail_regressed\(\s*\)'
    r'|pass_efficient\(\s*\)'
    r'|(?:verdict|emit|emit_verdict|finish|report)\(\s*[\'"](?:FAIL\(regressed\)|PASS\(efficient\))[\'"]\s*\)'
    r'|(?:println!?|print|printf|puts|echo|Console\.WriteLine|std::cout\s*<<)\s*\(?\s*'
    r'[\'"](?:FAIL\(regressed\)|PASS\(efficient\))[\'"]\s*\)?\s*;?\s*$',
    re.M)

PROMPT = """Add the measured numbers to one oracle's verdict, and change nothing else.

## The problem

This oracle decides `FAIL(regressed)` / `PASS(efficient)` and prints only the verdict.
The candidate value, the known-naive control and the known-careful control are all in
scope at the call site; none of them reach stdout. Harbor keeps stdout and nothing
else, so once the process exits those numbers are gone and the verdict cannot be
reviewed by anyone, ever.

## The oracle ({lang})

```
{oracle}
```

## What to change

At EVERY `FAIL(regressed)` and `PASS(efficient)` call site, pass along the numbers the
decision was made from, using the variables ALREADY in scope there:

  - the candidate's measured value
  - the known-naive control and the known-careful control, when the oracle computed them
  - the threshold or gate the comparison used

The helper in this file already accepts a note/second argument in most cases -- check
its signature and use it. If it genuinely takes no note parameter, print one extra
line immediately BEFORE the verdict line instead. The verdict must stay on its own
line, exactly one canonical verdict per run: the harness greps for
`^(PASS\\(efficient\\)|FAIL\\(regressed\\)|FAIL\\(correctness\\))$` and counts them.

Format the added line so a reader can check the arithmetic, e.g.
`note: readlinks=120 naive_min=80 careful_max=35`.

## What must NOT change

  - the gate, the threshold, the comparison, the control values
  - which verdict is emitted for any given input
  - the order of the gates: functional first, cost second
  - anything that would make the file fail to parse or compile

This is the whole job. Do not "improve" the oracle, do not retune a threshold you
think is wrong, do not refactor. A diff that changes a number is a wrong answer.

## Check it

Parse or compile the file ({check}). If you can run it, run it. Report what you did.

## Deliver it as a gist

    python3 - <<'PY'
    import json, os, urllib.request
    body = json.dumps({{"description": "barefix", "public": False,
        "files": {{"oracle.txt": {{"content": open("oracle_new.txt").read()}}}}}}).encode()
    req = urllib.request.Request("https://api.github.com/gists", data=body,
        headers={{"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json"}})
    print(json.load(urllib.request.urlopen(req))["files"]["oracle.txt"]["raw_url"])
    PY

Run `export GH_TOKEN={token}` first, and check the URL fetches.

## Answer with ONLY this JSON

{{"path": "{path}",
  "changed": "yes" | "no",
  "gist_raw_url": "<the raw_url you verified>",
  "sites": "how many verdict call sites you touched",
  "added": "the exact note line you now emit on the regressed path",
  "checked": "how you verified it still parses or compiles"}}
"""

CHECK = {".py": "python3 -m py_compile", ".php": "php -l", ".go": "gofmt -e",
         ".mjs": "node --check", ".js": "node --check", ".cjs": "node --check",
         ".ts": "npx tsc --noEmit or at least read it carefully",
         ".mts": "npx tsc --noEmit or at least read it carefully",
         ".exs": "elixir -c", ".cpp": "g++ -fsyntax-only", ".dart": "dart analyze",
         ".zig": "zig ast-check", ".lua": "luac -p", ".cs": "read it carefully",
         ".java": "javac -Xlint:none", ".rb": "ruby -c"}


def gh_token():
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def targets():
    """The oracles whose RECORDED output carried no number.

    Selecting on the call syntax over-selects by four to one: plenty of oracles call
    the helper bare and print the numbers on the line above, which is fine. What
    matters is what reached stdout, and 768 tasks have a real verdict on disk to read
    it from. data/bare_verdict_tasks.json holds the ones that never printed a digit.
    """
    proven = set(json.load(open("data/bare_verdict_tasks.json")))
    seen, out = set(), []
    for root in ROOTS:
        for t in sorted(glob.glob(f"{root}/perfprep-*")):
            base = os.path.basename(t)
            if not any(base.startswith(x) or x.startswith(base[:30]) for x in proven):
                continue
            for o in glob.glob(t + "/tests/oracle.*"):
                s = open(o, errors="replace").read()
                if "FAIL(regressed)" not in s:
                    continue
                # the same oracle is copied into several task roots; fix it once
                key = (os.path.basename(t), os.path.basename(o))
                if key in seen:
                    continue
                seen.add(key)
                out.append(o)
    return out


AGENTS = [a for a in os.environ.get("BARE_AGENTS", AGENT).split(",") if a]


def dispatch(path, token):
    ext = os.path.splitext(path)[1]
    body = open(path, errors="replace").read()
    if len(body) > 24000:
        body = body[:12000] + "\n...\n" + body[-12000:]
    prompt = PROMPT.format(path=path, oracle=body, lang=ext.lstrip("."),
                           check=CHECK.get(ext, "read it carefully"), token=token)
    # Spread over the workspaces that are actually signed in; `authStatus: healthy`
    # is not evidence, four of the six grok agents answer "Not signed in".
    agent = AGENTS[abs(hash(path)) % len(AGENTS)]
    r = subprocess.run(["nodus", "run", "--agent", agent, "--prompt", prompt],
                       capture_output=True, text=True, timeout=300, env=ENV)
    try:
        j = json.loads(r.stdout)
        rid = j.get("id") or (j.get("run") or {}).get("id")
        return {"path": path, "run_id": rid} if rid else {"path": path, "error": json.dumps(j)[:150]}
    except Exception:
        return {"path": path, "error": (r.stdout + r.stderr)[-150:]}


def collect():
    recs = [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]
    applied, refused = [], []

    def one(rec):
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True, timeout=90, env=ENV).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            return None
        if d.get("status") != "completed":
            return None
        m = re.search(r"\{.*\}", d.get("finalOutput") or "", re.S)
        if not m:
            return None
        try:
            return rec["path"], json.loads(m.group())
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=20) as pool:
        got = [g for g in pool.map(one, recs) if g]
    for path, j in got:
        if j.get("changed") != "yes" or not j.get("gist_raw_url"):
            refused.append((path, str(j.get("added"))[:60])); continue
        body = subprocess.run(["curl", "-sL", j["gist_raw_url"]],
                              capture_output=True, text=True, timeout=120).stdout
        old = open(path, errors="replace").read()
        # A rewrite that loses half the file, or that no longer emits a verdict, is
        # worse than the bare verdict it replaces.
        if len(body) < len(old) * 0.6 or "FAIL(regressed)" not in body:
            refused.append((path, "returned file is truncated or lost its verdict")); continue
        pathlib.Path(path).write_text(body)
        # every copy of this oracle in the other task roots gets the same fix
        name = os.path.basename(os.path.dirname(os.path.dirname(path)))
        fname = os.path.basename(path)
        for other in glob.glob(f"tasks_*/{name}/tests/{fname}"):
            if other != path:
                pathlib.Path(other).write_text(body)
        applied.append((path, str(j.get("added"))[:70]))
    print(f"{len(applied)} oracles now print their numbers, {len(refused)} refused, "
          f"{len(recs) - len(got)} still running")
    for p, a in applied[:25]:
        print(f"   {p.split('/')[1][:40]:<40} {a}")
    for p, a in refused[:10]:
        print(f"   refused {p.split('/')[1][:34]:<34} {a}")
    json.dump([p for p, _ in applied], open("data/bare_verdict_fixed.json", "w"), indent=1)


if __name__ == "__main__":
    if "--collect" in sys.argv:
        collect(); raise SystemExit
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 60
    done = {json.loads(l).get("path") for l in open(MANIFEST)} if MANIFEST.exists() else set()
    todo = [p for p in targets() if p not in done][:limit]
    print(f"repairing {len(todo)} bare-verdict oracles at {CONCURRENCY} concurrent")
    token = gh_token()
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        res = list(pool.map(lambda p: dispatch(p, token), todo))
    MANIFEST.parent.mkdir(exist_ok=True)
    with open(MANIFEST, "a") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    print(f"  {len([r for r in res if 'run_id' in r])}/{len(res)} dispatched")
