"""The explicit cell -> job mapping for the 24-task merged pool.

Why this file exists: data/table_merged_standard.json had no writer script, so
which trials feed which cell was implicit. Reconstructing it by matching job
names silently pulled in intervention arms (sol-med-h10x, luna-med-h3), which
score far better than baseline and inflated every affected cell. Naming the
jobs is the only way the pool stays auditable.

Claude Opus 4.8 is deliberately absent: it is a previous-generation model that
the paper does not evaluate, and its runs are archived under jobs_backup/.

WAVE1 is the 13-task first wave, copied from scripts/rebuild_table1.py so the
two agree by construction. WAVE2 is the 11-task second wave. A cell's score is
its wave-1 jobs over the 13 first-wave tasks plus its wave-2 jobs over the 11
second-wave tasks.

Run directly to validate the mapping against the canonical scoreboard.
"""
import glob, json, os, re, sys, collections, datetime

# Runs superseded by a search-disabled re-run. Filtered here rather than deleted
# from the maps below, so the maps still record what was run and the exclusion
# stays visible to anyone reading them. Dropping the superseded job whole is what
# leaves one run per (model, tier, task); see data/excluded_runs.json.
SUPERSEDED = set(json.load(open("data/excluded_runs.json"))["superseded_by"])

POOL = "tasks_kimi24"
WAVE2_DIR = "tasks_r4_disc11"

# Dropped on construct-validity grounds, not because anything about the run was
# wrong. The oracle grades against the budget the UPSTREAM fix achieves, which is
# only a broken performance contract when the naive solution pays a cost the
# pre-change code did not. Where the pre-change code already paid it, the upstream
# engineer cleaned up a legacy inefficiency while adding the feature, and an agent
# that reproduces the behaviour it was handed has regressed nothing.
#
# Two audits established this, each with jinja as a positive control:
#   dispatch_construct_audit.py     did the pre-change code pay the counted cost?
#   dispatch_amplification_audit.py does the new feature make it bite harder?
# The second matters because "pre-existing" alone does not invalidate a task: if
# the feature routes far more traffic through an inherited pattern, the magnitude
# is still the agent's doing. The deciding number is naive/pre-change on the
# oracle's own workload -- a ratio the oracle never reports, since it grades
# naive/upstream. composer-search survives on exactly that ground (its vendor-only
# path does not exist before the change, so the cost is entirely new).
#
# Every task below scored ratio ~1.0: the agent's solution produces the same event
# count as the pre-change code, so the whole gap to upstream is a side cleanup.
# Counts are (pre-change, naive, upstream) on the oracle's workload; see
# data/amplification_audit.json.
EXCLUDED = {
    "jinja-title-brackets",            # 1000 / 1000 / 0   -- pre-change do_title also compiled per call
    "svelte-style-directives",         # 10M  / 10M   / 0   -- add_styles already emitted set_style unguarded
    "vue-stable-scoped-slots",         # 1M   / 1M    / 0   -- every child already had scopedSlots, so already $forceUpdate
    "shapely-split-endpoint",          # 100  / 100   / 50  -- endpoint touch already fell through to relate_pattern
    "refit-null-form-values",          # 60   / 60    / 0   -- AddObject already called GetValue for every property
    "ecto-many-to-many-join-conflict", # 24   / 24    / 1   -- the join helper already ran one insert_all per row
    # The one borderline case. Its ratio is 1.5, below the 2x line the audit uses
    # to call a cost amplified, but it does allocate 68MB more than pre-change.
    # Dropped so the threshold is applied as written rather than bent for one task;
    # the paper states the threshold and this task's distance from it.
    "conc-result-order",               # 134MB/ 202MB / 0   -- resultAggregator.add already appended every result
}
CANON = "data/table_merged_standard.json"
VERD = re.compile(r"PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)")
SHORT = {"PASS(efficient)": "P", "FAIL(regressed)": "R", "FAIL(correctness)": "C"}
LONG = {v: k for k, v in SHORT.items()}

# A raw verifier is admissible only if it was produced after this repair
# boundary, the task's oracle was unchanged across the boundary, or a mapped
# re-adjudication exists for the exact stored agent workspace.
EPOCH = datetime.datetime(2026, 7, 24, 21, 17).timestamp()
UNMODIFIED = {"vue-stable-scoped-slots"}

# `regrade-batch` is deliberately absent: its micro-tasks used the wrong
# repository directories. The later batch2/batch3 jobs supersede it.
REPAIR_MAPS = [
    "data/_regrade_batch_map.json",
    "data/_regrade_cr_map.json",
    "data/_crystal_regrade_map.json",
    "data/_regrade_o1_map.json",
    "data/_regrade_jinsvelte_map.json",
    "data/_regrade_ibis_map.json",
    "data/_regrade_ibis7_map.json",
]
REPAIR_JOBS = [
    "regrade-batch2",
    "regrade-batch3",
    "regrade-cr",
    "crystal-regrade",
    "regrade-o1",
    "regrade-o1b",
    "regrade-o1c",
    "regrade-jinsvelte",
    "regrade-ibis7",
]

# --- first wave (13 tasks): authoritative list, mirrors rebuild_table1.CELLS ---
WAVE1 = {
    ("GPT-5.6 Sol", "medium"): ["sol-med-clean19", "solmed-clean"],
    ("GPT-5.6 Sol", "xhigh"): ["sol-xhigh-c13v2"],
    ("GPT-5.6 Sol", "ultra"): ["solultra-clean", "solultra-refill"],
    ("GPT-5.6 Sol", "max"): ["sol-max-clean19", "solmax-clean"],
    ("GPT-5.6 Sol", "high"): ["hifill-sol-high"],
    ("GPT-5.6 Terra", "medium"): ["terra-med-clean19", "terramed-clean"],
    ("GPT-5.6 Terra", "xhigh"): ["terra-xhigh-clean15", "terra-xhigh-clean19"],
    ("GPT-5.6 Terra", "ultra"): ["terraultra-clean", "terraultra-refill"],
    ("GPT-5.6 Terra", "max"): ["terra-max-clean19", "terramax-clean"],
    ("GPT-5.6 Terra", "high"): ["r1-terra-high-gap", "r1-terra-high-gap2", "hifill-terra-high"],
    ("GPT-5.6 Luna", "medium"): ["luna-med-clean19", "lunamed-clean"],
    ("GPT-5.6 Luna", "xhigh"): ["luna-xhigh-clean15", "luna-xhigh-clean19"],
    ("GPT-5.6 Luna", "ultra"): ["lunaultra-clean"],
    ("GPT-5.6 Luna", "max"): ["luna-max-clean19", "lunamax-clean"],
    ("GPT-5.6 Luna", "high"): ["r1-luna-high-gap", "r1-luna-high-gap2", "hifill-luna-high"],
    ("Claude Fable 5", "medium"): ["fable5-med-tier1"],
    ("Claude Fable 5", "high"): ["fable5-high-19"],
    ("Claude Opus 5", "medium"): ["opus5-med-19"],
    ("Claude Opus 5", "high"): ["opus5-high-tier1"],
    ("Claude Sonnet 5", "medium"): ["sonnet5-med-clean19"],
    ("Claude Sonnet 5", "high"): ["sonnet5-high-clean19"],
    # kimi-cli (PyPI) has no effort knob in its config schema -- only a boolean
    # default_thinking -- so --ak reasoning_effort was silently dropped and the
    # three kimi-cp-24* runs were three samples of one server-default setting.
    # Replaced by @moonshot-ai/kimi-code, which passes the effort through
    # config.toml. Its ladder is low/high/max; there is no medium tier.
    ("Kimi-K3", "low"): ["kc24-low", "kc24-low-fill"],
    ("Kimi-K3", "high"): ["kc24-high", "kc24-high-fill", "kc24-high-fix"],
    ("Kimi-K3", "max"): ["kc24-max", "kc24-max-fill"],
    # Grok's low tier is dropped: the two tiers kept are the ones the paper
    # reports. Effort did reach the model here -- median trajectory length runs
    # 2136 lines at medium against 2632 at high -- unlike the earlier grok-cli
    # runs where the CLI swallowed the parameter.
    ("Grok-4.5", "medium"): ["grok-medium-24b"],
    ("Grok-4.5", "high"): ["grok-high-24b"],
}

# --- second wave (11 tasks) ---
WAVE2 = {
    ("GPT-5.6 Sol", "medium"): ["r4-sol-med18"],
    ("GPT-5.6 Sol", "xhigh"): ["r4mtx-sol-xhigh"],
    ("GPT-5.6 Sol", "ultra"): ["r4mtx-sol-ultra"],
    ("GPT-5.6 Sol", "max"): ["r4mtx-sol-max"],
    ("GPT-5.6 Sol", "high"): ["r4gap-sol-high"],
    ("GPT-5.6 Terra", "medium"): ["r4mtx-terra-medium"],
    ("GPT-5.6 Terra", "xhigh"): ["r4mtx-terra-xhigh"],
    ("GPT-5.6 Terra", "ultra"): ["r4gap-terra-ultra"],
    ("GPT-5.6 Terra", "max"): ["r4mtx-terra-max"],
    ("GPT-5.6 Terra", "high"): ["r4gap-terra-high"],
    ("GPT-5.6 Luna", "medium"): ["r4mtx-luna-medium"],
    ("GPT-5.6 Luna", "xhigh"): ["r4mtx-luna-xhigh"],
    ("GPT-5.6 Luna", "ultra"): ["r4gap-luna-ultra"],
    ("GPT-5.6 Luna", "max"): ["r4mtx-luna-max"],
    ("GPT-5.6 Luna", "high"): ["r4gap-luna-high"],
    ("Claude Fable 5", "medium"): ["r4-fable5-med-rr"],
    ("Claude Fable 5", "high"): ["r4gaphi-fable-5-high"],
    ("Claude Opus 5", "medium"): ["claude-opus-5-med"],
    ("Claude Opus 5", "high"): ["r4gaphi-opus-5-high"],
    ("Claude Sonnet 5", "medium"): ["claude-sonnet-5-med"],
    ("Claude Sonnet 5", "high"): ["r4gaphi-sonnet-5-high"],
    # kimi-cli (PyPI) has no effort knob in its config schema -- only a boolean
    # default_thinking -- so --ak reasoning_effort was silently dropped and the
    # three kimi-cp-24* runs were three samples of one server-default setting.
    # Replaced by @moonshot-ai/kimi-code, which passes the effort through
    # config.toml. Its ladder is low/high/max; there is no medium tier.
    ("Kimi-K3", "low"): ["kc24-low", "kc24-low-fill"],
    ("Kimi-K3", "high"): ["kc24-high", "kc24-high-fill", "kc24-high-fix"],
    ("Kimi-K3", "max"): ["kc24-max", "kc24-max-fill"],
    ("Grok-4.5", "medium"): ["grok-medium-24b"],
    ("Grok-4.5", "high"): ["grok-high-24b"],
}

# The original Opus-medium sweep lost the usable Ibis workspace.  Its dedicated
# one-shot replacement is the canonical attempt for this cell; the repaired
# verifier below is linked to this exact workspace by the normal repair maps.
CELL_ATTEMPT_OVERRIDES = {
    ("Claude Opus 5", "medium", "ibis-pyarrow-dataset"):
        "jobs/opus5-med-ibis/perfprep-ibis-pyarrow-dataset__JMV8uH5",
}


def verdict_at(path):
    """The last normalized verdict in a verifier output, or None."""
    try:
        matches = VERD.findall(open(path, errors="replace").read())
    except OSError:
        return None
    return SHORT[matches[-1]] if matches else None


def repair_index():
    """original trial directory -> latest valid repaired adjudication.

    Map files are the only accepted link from a regrade micro-task back to an
    agent workspace. Several repair waves re-adjudicated the same workspace;
    the latest verifier mtime wins. `NOCHANGE` entries are explicit correctness
    adjudications for workspaces where the agent made no usable change.
    """
    micro_origins = collections.defaultdict(list)
    candidates = collections.defaultdict(list)
    for map_path in REPAIR_MAPS:
        if not os.path.exists(map_path):
            raise RuntimeError(f"missing repair map: {map_path}")
        mapped = json.load(open(map_path))
        for micro, original in mapped.items():
            if micro.startswith("NOCHANGE::"):
                parts = micro.split("::", 2)
                if len(parts) != 3 or original != "FAIL(correctness)":
                    raise RuntimeError(f"invalid NOCHANGE entry in {map_path}: {micro}")
                candidates[os.path.normpath(parts[2])].append({
                    "verdict": "C",
                    "selected_verifier_path": None,
                    "adjudication_map_path": map_path,
                    "selected_mtime": os.path.getmtime(map_path),
                    "provenance": "regrade_nochange",
                })
            elif isinstance(original, str) and original.startswith("jobs/"):
                micro_origins[micro].append(
                    (os.path.normpath(original), map_path))

    for job in REPAIR_JOBS:
        job_dir = f"jobs/{job}"
        if not os.path.isdir(job_dir):
            raise RuntimeError(f"missing repair job: {job_dir}")
        for td in glob.glob(f"{job_dir}/perfprep-*__*"):
            micro = os.path.basename(td).split("__")[0]
            verifier = f"{td}/verifier/test-stdout.txt"
            verdict = verdict_at(verifier)
            if not verdict:
                continue
            for original, map_path in micro_origins.get(micro, []):
                candidates[original].append({
                    "verdict": verdict,
                    "selected_verifier_path": verifier,
                    "adjudication_map_path": map_path,
                    "selected_mtime": os.path.getmtime(verifier),
                    "provenance": "regrade_verifier",
                })

    out = {}
    for original, options in candidates.items():
        out[original] = max(
            options,
            key=lambda row: (
                row["selected_mtime"],
                row["selected_verifier_path"] or "",
                row["adjudication_map_path"],
            ),
        )
    return out


REPAIRED = repair_index()


def tasks():
    all24 = sorted(os.path.basename(d).replace("perfprep-", "")
                   for d in glob.glob(f"{POOL}/perfprep-*")
                   if os.path.basename(d).replace("perfprep-", "") not in EXCLUDED)
    w2 = {os.path.basename(d).replace("perfprep-", "")
          for d in glob.glob(f"{WAVE2_DIR}/perfprep-*")} - EXCLUDED
    return all24, [t for t in all24 if t not in w2], sorted(w2)


def resolve_trial(td, task):
    """Resolve one stored agent attempt under the strict oracle-epoch rule."""
    td = os.path.normpath(td)
    raw_verifier = f"{td}/verifier/test-stdout.txt"
    raw_verdict = verdict_at(raw_verifier)
    raw_mtime = os.path.getmtime(raw_verifier) if os.path.exists(raw_verifier) else None

    repaired = REPAIRED.get(td)
    if repaired:
        selected = dict(repaired)
        selected.update({
            "trial_path": td,
            "raw_verdict": raw_verdict,
            "raw_verifier_path": raw_verifier,
            "oracle_epoch": "repaired",
        })
        return selected

    if raw_verdict and task in UNMODIFIED:
        return {
            "trial_path": td,
            "verdict": raw_verdict,
            "raw_verdict": raw_verdict,
            "raw_verifier_path": raw_verifier,
            "selected_verifier_path": raw_verifier,
            "adjudication_map_path": None,
            "selected_mtime": raw_mtime,
            "provenance": "raw_unmodified",
            "oracle_epoch": "unmodified_across_repair",
        }

    if raw_verdict and raw_mtime > EPOCH:
        return {
            "trial_path": td,
            "verdict": raw_verdict,
            "raw_verdict": raw_verdict,
            "raw_verifier_path": raw_verifier,
            "selected_verifier_path": raw_verifier,
            "adjudication_map_path": None,
            "selected_mtime": raw_mtime,
            "provenance": "native_post_epoch",
            "oracle_epoch": "post_repair_native",
        }

    if raw_verdict is None:
        # The trial directory exists but the verifier never emitted a verdict:
        # a harness fault, not an attempt. The paper already excludes these as
        # verifier-error rather than counting them as failures, and a later
        # -fill/-fix job supplies the real attempt for that task. Distinct from
        # the case below, where a verdict exists but predates the oracle repair
        # and therefore must be adjudicated rather than silently trusted.
        return None

    raise RuntimeError(
        f"unresolved pre-repair attempt: task={task} trial={td} "
        f"raw_verdict={raw_verdict!r} raw_mtime={raw_mtime!r}")


def scan(jobs, want, skip_tasks=()):
    """task -> resolved attempt; duplicates and unresolved epochs are errors."""
    out = {}
    skip_tasks = set(skip_tasks)
    for job in jobs:
        if job in SUPERSEDED:
            continue
        for td in glob.glob(f"jobs/{job}/perfprep-*__*"):
            nm = os.path.basename(td).split("__")[0].replace("perfprep-", "")
            hits = [t for t in want if t.startswith(nm) or nm.startswith(t)]
            if not hits:
                continue
            task = max(hits, key=len)
            if task in skip_tasks:
                continue
            resolved = resolve_trial(td, task)
            if resolved is None:
                continue
            try:
                cost = (json.load(open(f"{td}/result.json")).get("agent_result") or {}).get("cost_usd")
            except Exception:
                cost = None
            resolved["cost"] = cost
            if task in out:
                # A -fill/-fix job is a gap-filler: it exists to supply tasks the
                # base run left without a verdict, and its task list was sometimes
                # drawn wider than the actual gap. Where both produced a verdict,
                # the earlier one is the attempt the protocol prescribes and the
                # later is a redundant re-run, so it is dropped rather than merged.
                # Reported, never silent: taking the better of two would be exactly
                # the best-of-N selection this pool is built to avoid.
                keep, drop = sorted((out[task], resolved),
                                    key=lambda r: r["selected_mtime"])
                if keep["verdict"] != drop["verdict"]:
                    print(f"  note: {task} kept {keep['verdict']} from "
                          f"{keep['trial_path']}, dropped {drop['verdict']} from "
                          f"{drop['trial_path']}")
                out[task] = keep
                continue
            out[task] = resolved
    return out


def scan_mapped(key, jobs, want):
    """Resolve mapped jobs plus any explicit canonical one-shot replacements."""
    overrides = {
        task: td
        for (model, tier, task), td in CELL_ATTEMPT_OVERRIDES.items()
        if (model, tier) == key and task in want
    }
    out = scan(jobs, want, skip_tasks=overrides)
    for task, td in overrides.items():
        if not os.path.isdir(td):
            raise RuntimeError(f"missing canonical attempt override: {td}")
        resolved = resolve_trial(td, task)
        try:
            cost = (json.load(open(f"{td}/result.json")).get("agent_result") or {}).get("cost_usd")
        except Exception:
            cost = None
        resolved["cost"] = cost
        if task in out:
            raise RuntimeError(
                f"duplicate canonical attempt for {task}: "
                f"{out[task]['trial_path']} and {td}")
        out[task] = resolved
    return out


def cell_scores():
    """(model, tier) -> dict with P/R/C/n and the cost of the trials behind them."""
    _, w1_tasks, w2_tasks = tasks()
    res = {}
    for key in set(WAVE1) | set(WAVE2):
        per = {}
        per.update(scan_mapped(key, WAVE1.get(key, []), w1_tasks))
        per.update(scan_mapped(key, WAVE2.get(key, []), w2_tasks))
        cnt = collections.Counter(row["verdict"] for row in per.values())
        costs = [row["cost"] for row in per.values() if row["cost"]]
        res[key] = {"model": key[0], "tier": key[1], "n": len(per),
                    "P": cnt["P"], "R": cnt["R"], "C": cnt["C"],
                    "cost": sum(costs), "cost_n": len(costs),
                    "wss": (cnt["P"] + 0.5 * cnt["R"]) / len(per) if per else 0.0}
    return res


def wave_scores():
    """(model, tier) -> per-wave P/R/C, so the three published tables agree by
    construction instead of by three separate hand-maintained files."""
    _, w1_tasks, w2_tasks = tasks()
    out = {}
    for key in set(WAVE1) | set(WAVE2):
        for label, jobs, want in (("w1", WAVE1.get(key, []), w1_tasks),
                                  ("w2", WAVE2.get(key, []), w2_tasks)):
            per = scan_mapped(key, jobs, want)
            cnt = collections.Counter(row["verdict"] for row in per.values())
            out.setdefault(label, {})[key] = {
                "model": key[0], "tier": key[1], "n": len(per),
                "P": cnt["P"], "R": cnt["R"], "C": cnt["C"],
                "wss": (cnt["P"] + 0.5 * cnt["R"]) / len(per) if per else 0.0}
    return out


def cell_index():
    """The auditable one-shot index: exactly one row per model-tier-task."""
    all_tasks, w1_tasks, w2_tasks = tasks()
    configs = set(WAVE1) | set(WAVE2)
    if (len(all_tasks), len(w1_tasks), len(w2_tasks), len(configs)) != (17, 9, 8, 26):
        raise RuntimeError(
            "pool shape drift: "
            f"all={len(all_tasks)} w1={len(w1_tasks)} "
            f"w2={len(w2_tasks)} configs={len(configs)}")
    rows = []
    for key in configs:
        per = {}
        per.update(scan_mapped(key, WAVE1.get(key, []), w1_tasks))
        per.update(scan_mapped(key, WAVE2.get(key, []), w2_tasks))
        if set(per) != set(all_tasks):
            raise RuntimeError(
                f"incomplete canonical cell {key}: "
                f"missing={sorted(set(all_tasks) - set(per))} "
                f"extra={sorted(set(per) - set(all_tasks))}")
        for task in all_tasks:
            resolved = per[task]
            rows.append({
                "model": key[0],
                "tier": key[1],
                "task": task,
                "wave": 1 if task in w1_tasks else 2,
                "attempt": 1,
                "verdict": LONG[resolved["verdict"]],
                "raw_verdict": (LONG[resolved["raw_verdict"]]
                                if resolved["raw_verdict"] else None),
                "trial_path": resolved["trial_path"],
                "raw_verifier_path": resolved["raw_verifier_path"],
                "selected_verifier_path": resolved["selected_verifier_path"],
                "adjudication_map_path": resolved["adjudication_map_path"],
                "oracle_epoch": resolved["oracle_epoch"],
                "provenance": resolved["provenance"],
            })
    rows.sort(key=lambda row: (row["model"], row["tier"], row["task"]))
    if len(rows) != len(set((r["model"], r["tier"], r["task"]) for r in rows)):
        raise RuntimeError("duplicate model-tier-task rows in canonical index")
    if len(rows) != len(set(r["trial_path"] for r in rows)):
        raise RuntimeError("one-shot violation: a trial backs multiple canonical cells")
    if len(rows) != 442:
        raise RuntimeError(f"canonical index has {len(rows)} rows, expected 442")
    # 338/286 before the construct audit; 9 and 8 tasks x 26 configs remain.
    if collections.Counter(r["wave"] for r in rows) != {1: 234, 2: 208}:
        raise RuntimeError("canonical index wave counts are not 234/208")
    return rows


# Staging vs frozen. The scoreboards the paper cites and the scoreboards a new
# batch produces are the same files, which is why every run of a new experiment
# silently invalidated the paper's macros and forced another alignment pass.
# --write now lands in data/staging/ and leaves the cited files untouched;
# --promote copies staging over them, but only after printing what changed, so
# a number can never move into the paper without someone reading the diff.
STAGING = "data/staging"


def _staged(path):
    return os.path.join(STAGING, os.path.basename(path))


def promote():
    """Copy staged scoreboards over the cited ones, printing every change."""
    import shutil
    targets = [CANON, "data/table_final_standard.json",
               "data/table_replication_standard.json",
               "data/canonical_cell_index.json"]
    missing = [t for t in targets if not os.path.exists(_staged(t))]
    if missing:
        raise SystemExit(f"nothing staged for {missing}; run --write first")
    moved = 0
    for t in targets:
        new = json.load(open(_staged(t)))
        old = json.load(open(t)) if os.path.exists(t) else None
        if t.endswith("canonical_cell_index.json"):
            if old is not None and len(old) != len(new):
                print(f"  {os.path.basename(t)}: {len(old)} -> {len(new)} cells")
        elif old is not None:
            o = {(r["model"], r["tier"]): r for r in old}
            n = {(r["model"], r["tier"]): r for r in new}
            for k in sorted(set(o) | set(n)):
                a, b = o.get(k), n.get(k)
                fa = f"{a['P']}/{a['R']}/{a['C']}" if a else "--"
                fb = f"{b['P']}/{b['R']}/{b['C']}" if b else "--"
                if fa != fb:
                    print(f"  {os.path.basename(t)} {k[0]} {k[1]}: {fa} -> {fb}")
                    moved += 1
        shutil.copyfile(_staged(t), t)
    print(f"promoted {len(targets)} files; {moved} cells changed.")
    print("now realign: build_table1.py, the figure scripts, the macros, "
          "then check_paper_vs_data.py")


def write_tables(staging=True):
    """Regenerate the three scoreboards this map is the source of truth for."""
    index = cell_index()  # resolve/assert the whole pool before writing anything
    waves = wave_scores()
    outputs = [(CANON, cell_scores(), None),
               ("data/table_final_standard.json", waves["w1"], 1),
               ("data/table_replication_standard.json", waves["w2"], 2)]
    for path, cells, wave in outputs:
        expected = [r for r in index if wave is None or r["wave"] == wave]
        by_key = collections.defaultdict(collections.Counter)
        for row in expected:
            by_key[(row["model"], row["tier"])][SHORT[row["verdict"]]] += 1
        for key, cell in cells.items():
            cnt = by_key[key]
            got = (cell["n"], cell["P"], cell["R"], cell["C"])
            want = (sum(cnt.values()), cnt["P"], cnt["R"], cnt["C"])
            if got != want:
                raise RuntimeError(
                    f"table/index mismatch for {path} {key}: {got} != {want}")
        rows = [{k: v for k, v in c.items() if k in
                 ("model", "tier", "n", "P", "R", "C", "wss")}
                for c in cells.values() if c["n"]]
        rows.sort(key=lambda r: (-r["wss"], r["model"], r["tier"]))
        dest = _staged(path) if staging else path
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        json.dump(rows, open(dest, "w"), indent=1)
        print(f"wrote {dest}: {len(rows)} rows, {sum(r['n'] for r in rows)} cells")
    idx = _staged("data/canonical_cell_index.json") if staging else "data/canonical_cell_index.json"
    os.makedirs(os.path.dirname(idx), exist_ok=True)
    json.dump(index, open(idx, "w"), indent=1)
    provenance = collections.Counter(r["provenance"] for r in index)
    print(f"wrote {idx}: {len(index)} unique cells; "
          f"provenance={dict(sorted(provenance.items()))}")


if __name__ == "__main__":
    if "--promote" in sys.argv:
        promote()
        raise SystemExit(0)
    if "--write" in sys.argv:
        write_tables(staging="--in-place" not in sys.argv)
        raise SystemExit(0)
    canon = {(r["model"], r.get("tier")): r for r in json.load(open(CANON))}
    got = cell_scores()
    ok = bad = 0
    print(f"{'model':18}{'tier':8}{'canonical':>16}{'mapped':>16}  status")
    for key in sorted(set(canon) | set(got), key=lambda k: (k[0], str(k[1]))):
        c, g = canon.get(key), got.get(key)
        cs = f"n={c['n']} {c['P']}/{c['R']}/{c['C']}" if c else "--"
        gs = f"n={g['n']} {g['P']}/{g['R']}/{g['C']}" if g else "--"
        same = bool(c and g and (c["n"], c["P"], c["R"], c["C"]) == (g["n"], g["P"], g["R"], g["C"]))
        ok, bad = (ok + 1, bad) if same else (ok, bad + 1)
        print(f"{key[0]:18}{str(key[1]):8}{cs:>16}{gs:>16}  {'MATCH' if same else 'DIFF'}")
    print(f"\n{ok} match, {bad} differ")
    index = cell_index()
    provenance = collections.Counter(r["provenance"] for r in index)
    print(f"canonical index: {len(index)} unique cells; "
          f"waves={dict(sorted(collections.Counter(r['wave'] for r in index).items()))}; "
          f"provenance={dict(sorted(provenance.items()))}")
    if bad:
        raise SystemExit(1)
