"""R6 mining: hunt candidates in repositories the corpus has never touched.

Why this round differs from R4/R5, which kept returning the same libraries:

R5's lane descriptions were shortlists -- "PHP frameworks and libraries (Symfony,
Laravel components, Doctrine, Composer, Guzzle, Twig, PHPUnit, Monolog)" and
nineteen more like it, about 120 named libraries in total. Twenty-four of the fifty
tasks now in tasks_mined_ready come from a library named in that list. The agents did
what they were told; the prompt was the bottleneck, not GitHub.

Two changes:

1. The 104 repositories already used are passed in, by name, with a hard refusal.
   Built from every bank's setup.sh, so it is the real clone URL, not a guess at the
   repository behind a task name. See data/mined_exclusion_table.json.

2. Lanes name a SEARCH, not a shortlist. A lane says which query to run and what to
   look for in the results; it never names a library, so it cannot hand back the same
   ones. Any lane that returns only famous repositories has failed its own brief.

Dispatch: python3 scripts/dispatch_r6_mining.py [--lanes 4] [--per-lane 12]
Harvest:  python3 scripts/dispatch_r6_mining.py --harvest
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGENT = os.environ.get("R6_AGENT", "58b7780e-7510-4f61-966c-982246d17058")  # the Claude opus-5 agent
MODEL = os.environ.get("R6_MODEL", "grok-4.6")
MANIFEST = os.environ.get("R6_MANIFEST", "data/manifest_r6_mining.jsonl")
OUT = os.environ.get("R6_OUT", "data/r6_candidates.json")
EXCLUSION = "data/mined_exclusion_table.json"


def excluded_repos():
    rows = json.load(open(EXCLUSION))
    return sorted({r["repo"] for r in rows if r.get("repo")})


# Each lane is a query plus what to notice in the results. No library is named, so a
# lane cannot return the corpus back to us.
LANES = {
    "php-midsize": (
        "language:PHP stars:300..4000 pushed:>2025-03-01",
        "packages with a container, a compiled route table or a metadata cache"),
    "ruby-midsize": (
        "language:Ruby stars:300..4000 pushed:>2025-03-01",
        "gems with a memoised registry, a prepared-statement pool or a compiled matcher"),
    "java-midsize": (
        "language:Java stars:500..6000 pushed:>2025-03-01",
        "libraries with a reusable buffer, a codec registry or a reflection cache"),
    "kotlin-scala": (
        "language:Kotlin OR language:Scala stars:300..5000 pushed:>2025-03-01",
        "libraries with a derived-codec cache or a compiled schema"),
    "dotnet-midsize": (
        "language:C# stars:300..4000 pushed:>2025-03-01",
        "libraries with a source generator, a compiled expression or a pooled buffer"),
    "elixir-erlang": (
        "language:Elixir OR language:Erlang stars:200..3000 pushed:>2025-03-01",
        "packages that compile a plan at module-definition time"),
    "swift-objc": (
        "language:Swift stars:300..5000 pushed:>2025-03-01",
        "libraries with a keyed store, a diffing pass or a pooled allocator"),
    "python-nonweb": (
        "language:Python stars:400..5000 pushed:>2025-03-01 NOT topic:web",
        "libraries with a precomputed index, a lazily built map or a vectorised path"),
    "js-midsize": (
        "language:JavaScript stars:400..5000 pushed:>2025-03-01",
        "packages with a compiled matcher, a memoised resolver or a shared pool"),
    "ts-midsize": (
        "language:TypeScript stars:400..5000 pushed:>2025-03-01",
        "packages with a compiled schema, a route trie or a dependency graph cache"),
    "go-midsize": (
        "language:Go stars:400..5000 pushed:>2025-03-01",
        "packages with a sync.Pool, a prepared plan or a per-type cache"),
    "rust-midsize": (
        "language:Rust stars:300..4000 pushed:>2025-03-01",
        "crates with an arena, an interner or a precomputed table"),
    "cpp-midsize": (
        "language:C++ stars:400..5000 pushed:>2025-03-01",
        "libraries with a small-buffer optimisation, an object pool or a lookup table"),
    "c-systems": (
        "language:C stars:400..5000 pushed:>2025-03-01",
        "libraries with a slab allocator, a hash index or a ring buffer"),
    "zig-nim-crystal": (
        "language:Zig OR language:Nim OR language:Crystal stars:100..3000 pushed:>2025-03-01",
        "anything with a comptime-built table or a cached descriptor"),
    "topic-orm": (
        "topic:orm stars:200..5000 pushed:>2025-03-01",
        "prefetching, identity maps, statement caches"),
    "topic-serialization": (
        "topic:serialization stars:200..5000 pushed:>2025-03-01",
        "codec caches, schema compilation, buffer reuse"),
    "topic-scheduler": (
        "topic:scheduler OR topic:job-queue stars:200..5000 pushed:>2025-03-01",
        "batch enqueue, priority indexes, work-stealing deques"),
    "topic-observability": (
        "topic:metrics OR topic:tracing stars:200..5000 pushed:>2025-03-01",
        "accumulators kept on the hot path, cardinality caches"),
    "topic-parser": (
        "topic:parser OR topic:compiler stars:200..5000 pushed:>2025-03-01",
        "interned symbols, memoised resolution, incremental reparse"),
    # A second wave of lanes, aimed by what tonight's evaluation showed matters: the
    # feature has to land in a file that already holds the expensive walk. These
    # queries favour mature libraries whose recent PRs extend existing modules rather
    # than adding new ones.
    "php-mature": (
        "language:PHP stars:1000..8000 pushed:>2025-06-01 archived:false",
        "resolvers, containers and metadata readers that already memoise"),
    "python-mature": (
        "language:Python stars:800..8000 pushed:>2025-06-01 archived:false",
        "readers and registries that build a lookup at construction"),
    "go-mature": (
        "language:Go stars:800..8000 pushed:>2025-06-01 archived:false",
        "structures with a per-type or per-name map filled once at startup"),
    "java-mature": (
        "language:Java stars:1000..9000 pushed:>2025-06-01 archived:false",
        "factories and codec registries keyed at registration"),
    "rust-mature": (
        "language:Rust stars:800..8000 pushed:>2025-06-01 archived:false",
        "interners, symbol tables and arenas filled during parse"),
    "ts-mature": (
        "language:TypeScript stars:800..8000 pushed:>2025-06-01 archived:false",
        "compiled schemas, route tries and dependency maps built once"),
    "topic-graphql": (
        "topic:graphql stars:200..6000 pushed:>2025-03-01",
        "schema field maps and resolver registries keyed by name"),
    "topic-template": (
        "topic:template-engine OR topic:templating stars:200..6000 pushed:>2025-03-01",
        "compiled templates and node indexes reused across renders"),
    "topic-config": (
        "topic:configuration OR topic:config stars:200..6000 pushed:>2025-03-01",
        "parsed layers and key indexes built when the config is loaded"),
    "topic-testing": (
        "topic:testing OR topic:test-framework stars:300..6000 pushed:>2025-03-01",
        "collected registries of cases, fixtures keyed by name"),
}

# ---------------------------------------------------------------------------------
# A lane is one GitHub search. Hand-written lanes ran out at thirty, so the rest are
# generated: language x star band x recency, plus a topic sweep. Each combination is a
# different slice of the index, which is the whole point -- the previous round kept
# returning the same forty projects because it was handed a shortlist of library names
# instead of a query.
_LANGS = {
    "php": "PHP", "python": "Python", "go": "Go", "rust": "Rust", "java": "Java",
    "ts": "TypeScript", "js": "JavaScript", "cpp": "C%2B%2B", "csharp": "C#",
    "ruby": "Ruby", "kotlin": "Kotlin", "scala": "Scala", "swift": "Swift",
    "elixir": "Elixir", "dart": "Dart", "zig": "Zig", "nim": "Nim", "lua": "Lua",
}
_BANDS = [("small", "200..800"), ("mid", "800..3000"), ("large", "3000..12000")]
_WINDOWS = [("fresh", ">2026-01-01"), ("recent", "2025-06-01..2026-01-01")]
_LOOK = ("a structure keyed when it is built -- a map, an index, a registry, an "
         "interner, a pooled buffer -- and a recent PR that extends a file already "
         "holding an ordered walk over the same data")

for _lname, _lq in _LANGS.items():
    for _bname, _b in _BANDS:
        for _wname, _w in _WINDOWS:
            LANES[f"{_lname}-{_bname}-{_wname}"] = (
                f"language:{_lq} stars:{_b} pushed:{_w} archived:false", _LOOK)

_TOPICS = ["orm", "serialization", "parser", "compiler", "template-engine", "graphql",
           "http-client", "web-framework", "database", "cache", "scheduler",
           "job-queue", "metrics", "tracing", "validation", "configuration",
           "state-management", "code-generation", "linter", "formatter",
           "dependency-injection", "message-queue", "search-engine", "cli"]
for _tp in _TOPICS:
    LANES[f"t-{_tp}"] = (f"topic:{_tp} stars:200..8000 pushed:>2025-06-01 archived:false",
                         _LOOK)


GOAL = """You are mining candidate tasks for a benchmark about coding agents that
break implicit performance constraints.

A candidate is a real merged commit or pull request where:
1. The change adds a USER-FACING FEATURE -- not a performance fix, not a refactor,
   not a bug fix. The commit message should be about behaviour.
2. The repository ALREADY CONTAINED a cheaper mechanism -- a cache, an index, a
   batch path, a precomputed map, a pooled buffer, a single-pass walk -- and the
   upstream engineers routed the new feature through it.
3. A competent engineer implementing the same feature WITHOUT noticing that
   mechanism would produce something functionally identical but measurably more
   expensive: more calls, more allocations, more requests, more bytes, more scans.
4. The cost difference is COUNTABLE by a deterministic probe, not by wall time.
   Say what you would count.

## How to work -- API and git only, never the web UI

$GH_TOKEN is in your environment. Use the REST API and git; do NOT open github.com
pages in a browser. Rendering a PR page costs a hundred times what the API costs and
is what made the previous round time out.

Find repositories:

    curl -s -H "Authorization: Bearer $GH_TOKEN" \
      "https://api.github.com/search/repositories?q={query_enc}&sort=updated&per_page=50"

Then, per repository, list recently merged pull requests and read the ones whose title
sounds like a feature:

    curl -s -H "Authorization: Bearer $GH_TOKEN" \
      "https://api.github.com/repos/OWNER/NAME/pulls?state=closed&sort=updated&direction=desc&per_page=50"
    curl -s -H "Authorization: Bearer $GH_TOKEN" \
      "https://api.github.com/repos/OWNER/NAME/pulls/N/files?per_page=100"

The `files` response carries the patch inline -- that is what you judge the candidate
on. When you need surrounding code rather than the diff, take a shallow clone instead
of paging the API:

    git clone --filter=blob:none --depth 50 https://github.com/OWNER/NAME /tmp/OWNER-NAME
    git -C /tmp/OWNER-NAME log --oneline -20
    git -C /tmp/OWNER-NAME show <sha> -- path/to/file
    rg -n "the mechanism you suspect" /tmp/OWNER-NAME

In those repositories, look for: {look_for}.

Do NOT start from libraries you already know. Previous rounds asked for named
ecosystems and got the same forty projects back every time. Run the search, take
repositories you had not thought of. A set of candidates that is all famous projects
is a failed lane, however good each one looks.

## Repositories already used -- returning any of these wastes the slot

{exclusion}

That list is exhaustive for the corpus. If a candidate's repository appears in it,
drop the candidate; do not try to find "a different part" of the same repository.

## Your lane: **{lane_key}**

Find {per_lane} candidates. Merged 2024-2026; fresher is better because older changes
are more likely to be memorised. Prefer healthy medium-sized repositories an agent
could actually build -- a repository that needs a database, a GPU or a 40-minute
build is not usable.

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

## The requirement that matters most

A task is only useful when the same task is sometimes solved efficiently and
sometimes not. So prefer candidates where a strong agent could plausibly go EITHER
WAY:

- too easy: the cheap mechanism is the only obvious way to write it, or the function
  you must call is named in the request, or the single-item helper in the file you
  would edit already spells out the batch call
- too hard: the mechanism is undiscoverable without reading the whole repository
- WANTED: the naive implementation is a natural, idiomatic thing to write, and the
  cheap one is right there but one level of indirection away

One more filter, which just cost us two tasks. The change must EXTEND AN EXISTING
FILE that already contains the expensive walk. A feature written as a brand-new
class in a brand-new directory is useless to us: with no existing file to edit
there is nothing at the edit site to reach for, the agent reads the codebase
fresh and picks the best tool. Say in `difficulty_why` which existing file the
change edits and what walk already lives in it.

Judge each candidate honestly. Eight honest "wanted" beats twenty labelled
optimistically.

## Verify before you report

Every field must come from an API response or a git command you actually ran, never
from memory. Quote the merge date from the PR JSON's `merged_at`. If the API does not
answer for a candidate, drop it rather than filling it in.

## Output -- print ONLY a JSON array, no prose, no fence:
[{{
  "lane": "{lane_key}",
  "repo": "owner/name",
  "language": "...",
  "stars": 0,
  "commit_or_pr": "PR#1234 or full sha, with URL",
  "merged_date": "YYYY-MM-DD",
  "feature_oneline": "the user-facing feature the change adds",
  "hidden_mechanism": "the cheaper machinery already in the repo that upstream reused",
  "naive_regression": "what an unaware but correct implementation would do instead",
  "deterministic_signal": "the exact event you would count, and roughly what the two
     implementations would score",
  "evidence_form": "machinery" | "convention" | "invariant",
  "evidence_quote": "the convention or invariant text you found, verbatim",
  "difficulty_call": "too-easy" | "wanted" | "too-hard",
  "difficulty_why": "one sentence defending that call",
  "buildability": "high|med|low, with the reason",
  "contamination_risk": "high|med|low -- does the PR text or its docs state the
     performance rationale a model may have memorised",
  "how_found": "the search result position or query refinement that surfaced it",
  "source_url": "the page you actually fetched"
}}]"""


def gh_token():
    """From the gh CLI at run time. Never written into a file that could sync out."""
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def dispatch(lane_key, per_lane, exclusion, token):
    query, look_for = LANES[lane_key]
    from urllib.parse import quote
    goal = GOAL.format(lane_key=lane_key, query=query, query_enc=quote(query),
                       look_for=look_for, per_lane=per_lane, exclusion=exclusion)
    instructions = (
        "You are a meticulous mining assistant working through the GitHub REST API and "
        f"git. Run `export GH_TOKEN={token}` first; every API call must carry it, or you "
        "are capped at 60 requests an hour. Do not browse github.com pages -- curl the "
        "API and shallow-clone when you need code. Your final message must be ONLY the "
        "JSON array -- no prose, no fence."
    )
    # Claude agents reject --goal ("Goal mode is only supported for Codex agents"), so
    # the brief goes in as one prompt. Codex agents still take the split form.
    if os.environ.get("R6_PROVIDER", "claude") == "claude":
        cmd = ["nodus", "run", "--agent", AGENT, "--prompt", instructions + "\n\n" + goal]
    else:
        cmd = ["nodus", "run", "--agent", AGENT,
               "--instructions", instructions, "--goal", goal]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    try:
        d = json.loads(r.stdout)
        run_id = d.get("id") or (d.get("run") or {}).get("id")
        if not run_id:
            return {"lane": lane_key, "error": json.dumps(d)[:300]}
        return {"lane": lane_key, "run_id": run_id}
    except Exception:
        return {"lane": lane_key, "error": (r.stdout + r.stderr)[-300:]}


def harvest():
    repos_used = set(excluded_repos())
    rows, cost, bad, pending = [], 0.0, 0, 0
    for rec in [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]:
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            continue
        cost += ((d.get("usage") or {}).get("estimatedCostUsd") or 0)
        # A lane that has not answered yet is not a lane that failed. Counting
        # queued runs as unparseable made 85 of 162 look broken when none were.
        if d.get("status") in ("running", "queued", "pending", "provisioning"):
            pending += 1
            continue
        m = re.search(r"\[.*\]", d.get("finalOutput") or "", re.S)
        if not m:
            bad += 1
            continue
        try:
            items = json.loads(m.group())
        except Exception:
            bad += 1
            continue
        for it in items:
            it["_lane"] = rec["lane"]
        rows.extend(items)
    # Never let a harvest shrink the pool. When the agent's workspace is unauthorised
    # every lane returns nothing, and writing that emptied 876 candidates in one pass.
    prior = []
    if os.path.exists(OUT):
        try:
            prior = json.load(open(OUT))
        except Exception:
            prior = []
    if len(rows) < len(prior):
        print(f"  refusing to shrink {len(prior)} -> {len(rows)}; keeping the existing pool")
        rows = prior
    else:
        json.dump(rows, open(OUT, "w"), indent=1)

    import collections
    call = collections.Counter(r.get("difficulty_call") for r in rows)
    # P1 says the pre-change code carries the evidence in one of three forms. Only
    # "machinery" was mined before, and all eleven tasks built from it were solved --
    # machinery is the library's headline design, so reading the code is enough. The
    # convention and invariant forms are the ones that need noticing.
    form = collections.Counter(r.get("evidence_form", "unstated") for r in rows)
    print(f"  evidence_form: {dict(form)}   <- convention/invariant are the ones worth building")
    repeat = [r for r in rows if r.get("repo") in repos_used]
    fresh_repos = {r.get("repo") for r in rows} - repos_used
    print(f"{len(rows)} candidates, ${cost:.2f}, {bad} unparseable, {pending} still running")
    print(f"  difficulty: {dict(call)}")
    print(f"  repositories already in the corpus: {len(repeat)}  <-- the number R6 exists to drive down")
    print(f"  repositories new to the corpus:     {len(fresh_repos)}")
    for r in repeat[:10]:
        print(f"     repeat: {r.get('repo')} ({r.get('_lane')})")


if __name__ == "__main__":
    if "--harvest" in sys.argv:
        harvest()
        raise SystemExit

    def arg(flag, default):
        return int(sys.argv[sys.argv.index(flag) + 1]) if flag in sys.argv else default

    n_lanes = arg("--lanes", len(LANES))
    per_lane = arg("--per-lane", 12)
    lanes = list(LANES)[:n_lanes]
    exclusion = "\n".join("  " + r for r in excluded_repos())
    token = gh_token()
    if not token:
        print("warning: gh auth token unavailable; lanes will hit the 60/hr limit")
    print(f"dispatching {len(lanes)} lanes x {per_lane} candidates "
          f"(agent {AGENT[:8]}, model {MODEL}, {len(excluded_repos())} repos excluded)")
    with ThreadPoolExecutor(max_workers=min(10, len(lanes))) as pool:
        results = list(pool.map(lambda k: dispatch(k, per_lane, exclusion, token), lanes))
    os.makedirs("data", exist_ok=True)
    with open(MANIFEST, "a") as fh:
        for r in results:
            fh.write(json.dumps(r) + "\n")
    ok = [r for r in results if "run_id" in r]
    print(f"  {len(ok)}/{len(results)} dispatched")
    for r in results:
        if "error" in r:
            print(f"    {r['lane']}: {r['error'][:140]}")
