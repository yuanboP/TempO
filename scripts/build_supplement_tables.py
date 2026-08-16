"""Generate legacy result-table audit output from the canonical one-shot map."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


MODEL_ORDER = {
    name: i
    for i, name in enumerate(
        (
            "GPT-5.6 Sol",
            "GPT-5.6 Terra",
            "GPT-5.6 Luna",
            "Claude Fable 5",
            "Claude Opus 5",
            "Claude Sonnet 5",
            "Kimi-K3",
            "Grok-4.5",
        )
    )
}
TIER_ORDER = {
    name: i
    for i, name in enumerate(("low", "medium", "high", "xhigh", "ultra", "max"))
}
VERDICTS = {
    "PASS(efficient)": "P",
    "FAIL(regressed)": "R",
    "FAIL(correctness)": "C",
}
WAVE_ONE = (
    "celery-gevent-terminate",
    "cement-file-log",
    "cement-generate-vars",
    "composer-search",
    "crystal-pg-codec-lookup",
    "ibis-pyarrow-dataset",
    "lodash-by-iteratee",
    "redis-client-unblock",
    "sphinx-type-alias-xref",
)
WAVE_TWO = (
    "aiohttp-parser-middleware",
    "cli-project-item-field-columns",
    "cpp-httplib-static-validators",
    "elysia-nested-multipart",
    "fiber-binding-source-order",
    "openmetadata-openlineage-symlink-resolution",
    "sglang-reasoning-usage",
    "taskflow-task-priorities",
)

TASK_META = {
    "aiohttp-parser-middleware": ("Aiohttp parser", "Python", "aio-libs/aiohttp"),
    "celery-gevent-terminate": ("Celery gevent", "Python", "celery/celery"),
    "cement-file-log": ("Cement file log", "Python", "datafolklabs/cement"),
    "cement-generate-vars": ("Cement variables", "Python", "datafolklabs/cement"),
    "cli-project-item-field-columns": ("GitHub CLI fields", "Go", "cli/cli"),
    "composer-search": ("Composer search", "PHP", "composer/composer"),
    "conc-result-order": ("Conc result order", "Go", "sourcegraph/conc"),
    "cpp-httplib-static-validators": ("cpp-httplib ETags", "C++", "yhirose/cpp-httplib"),
    "crystal-pg-codec-lookup": ("Crystal PG codec", "TypeScript", "graphile/crystal"),
    "ecto-many-to-many-join-conflict": ("Ecto join conflict", "Elixir", "elixir-ecto/ecto"),
    "elysia-nested-multipart": ("Elysia multipart", "TypeScript", "elysiajs/elysia"),
    "fiber-binding-source-order": ("Fiber binding", "Go", "gofiber/fiber"),
    "ibis-pyarrow-dataset": ("Ibis Dataset", "Python", "ibis-project/ibis"),
    "jinja-title-brackets": ("Jinja title", "Python", "pallets/jinja"),
    "lodash-by-iteratee": ("Lodash iteratees", "JavaScript", "lodash/lodash"),
    "openmetadata-openlineage-symlink-resolution": (
        "OpenMetadata links",
        "Python",
        "open-metadata/OpenMetadata",
    ),
    "redis-client-unblock": ("Redis unblock", "C", "redis/redis"),
    "refit-null-form-values": ("Refit null forms", "C#", "reactiveui/refit"),
    "sglang-reasoning-usage": ("SGLang usage", "Python", "sgl-project/sglang"),
    "shapely-split-endpoint": ("Shapely split", "Python", "shapely/shapely"),
    "sphinx-type-alias-xref": ("Sphinx aliases", "Python", "sphinx-doc/sphinx"),
    "svelte-style-directives": ("Svelte styles", "JavaScript", "sveltejs/svelte"),
    "taskflow-task-priorities": ("Taskflow priorities", "C++", "taskflow/taskflow"),
    "vue-stable-scoped-slots": ("Vue scoped slots", "JavaScript", "vuejs/vue"),
}


def esc(value: str) -> str:
    return (
        value.replace("\\", r"\textbackslash{}")
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("#", r"\#")
        .replace("_", r"\_")
    )


def pct(numerator: int, denominator: int) -> str:
    return "--" if not denominator else f"{100 * numerator / denominator:.1f}\\%"


def verdict_code(verdict: str) -> str:
    if verdict.startswith("PASS"):
        return "P"
    if verdict == "FAIL(regressed)":
        return "R"
    return "C"


def collect():
    canonical = json.loads((ROOT / "data/canonical_cell_index.json").read_text())
    all_tasks = WAVE_ONE + WAVE_TWO
    if {row["task"] for row in canonical} != set(all_tasks):
        raise SystemExit("canonical task set does not match the final scored roster")
    keys = sorted(
        {(row["model"], row["tier"]) for row in canonical},
        key=lambda key: (MODEL_ORDER[key[0]], TIER_ORDER[key[1]]),
    )
    cells = {key: {} for key in keys}
    task_counts = {task: collections.Counter() for task in all_tasks}
    for row in canonical:
        key = (row["model"], row["tier"])
        task = row["task"]
        if task in cells[key]:
            raise SystemExit(f"duplicate canonical cell: {key[0]}/{key[1]}/{task}")
        verdict = VERDICTS[row["verdict"]]
        cells[key][task] = {"verdict": verdict}
        task_counts[task][verdict] += 1
    return all_tasks, WAVE_ONE, WAVE_TWO, keys, cells, task_counts


def build_tex(allow_incomplete: bool) -> tuple[str, list[tuple[str, str, str]]]:
    all_tasks, wave1, wave2, keys, cells, task_counts = collect()
    assert len(all_tasks) == 17
    assert len(wave1) == 9 and len(wave2) == 8
    assert len(keys) == 26
    assert set(all_tasks) <= set(TASK_META)

    missing = [
        (model, tier, task)
        for model, tier in keys
        for task in all_tasks
        if task not in cells[(model, tier)]
    ]
    if missing and not allow_incomplete:
        sample = ", ".join("/".join(item) for item in missing[:4])
        raise SystemExit(f"{len(missing)} canonical cells are missing: {sample}")

    total = collections.Counter()
    for per in cells.values():
        total.update(cell["verdict"] for cell in per.values())
    lines = [
        "% Generated by scripts/build_supplement_tables.py; do not edit.",
        rf"\newcommand{{\SuppCells}}{{{sum(total.values())}}}",
        rf"\newcommand{{\SuppPass}}{{{total['P']}}}",
        rf"\newcommand{{\SuppReg}}{{{total['R']}}}",
        rf"\newcommand{{\SuppCorr}}{{{total['C']}}}",
        rf"\newcommand{{\SuppRotRate}}{{{pct(total['R'], total['P'] + total['R'])}}}",
        rf"\newcommand{{\SuppWSSHalf}}{{{pct(total['P'] + 0.5 * total['R'], sum(total.values()))}}}",
        rf"\newcommand{{\SuppMissing}}{{{len(missing)}}}",
    ]
    lines.extend(
        (
            "",
            r"\begin{table*}[t]",
            r"\centering\small",
            r"\setlength{\tabcolsep}{2.8pt}",
            r"\begin{tabular}{llrrrrrrr}",
            r"\toprule",
            r"Model & Effort & $N$ & Eff. & Gap & Inc. & Pass & Rot & WSS \\",
            r"\midrule",
        )
    )
    previous_model = None
    for key in keys:
        model, tier = key
        count = collections.Counter(v["verdict"] for v in cells[key].values())
        n = sum(count.values())
        if previous_model is not None and model != previous_model:
            lines.append(r"\addlinespace")
        lines.append(
            f"{esc(model)} & {esc(tier)} & {n} & "
            f"{count['P']} & {count['R']} & "
            f"{count['C']} & {pct(count['P'] + count['R'], n)} & "
            f"{pct(count['R'], count['P'] + count['R'])} & "
            f"{pct(count['P'] + 0.5 * count['R'], n)} \\\\"
        )
        previous_model = model
    lines.extend(
        (
            r"\bottomrule",
            r"\end{tabular}",
            r"\caption{Complete one-shot model--effort table. Pass, Rot, and",
            r"WSS use the definitions in Section~\ref{sec:tables}.}",
            r"\label{tab:supp-configs}",
            r"\end{table*}",
            "",
            r"\begin{table*}[t]",
            r"\centering\small",
            r"\setlength{\tabcolsep}{2.4pt}",
            r"\begin{tabular}{lllrrrrrrr}",
            r"\toprule",
            r"Task & Language & Repository & Eff. & Gap & Inc. & $N$ & Pass & Rot & WSS \\",
            r"\midrule",
        )
    )
    for task in wave1 + wave2:
        short, lang, repo = TASK_META[task]
        count = task_counts[task]
        n = sum(count.values())
        lines.append(
            f"{esc(short)} & {esc(lang)} & {esc(repo)} & {count['P']} & "
            f"{count['R']} & {count['C']} & {n} & "
            f"{pct(count['P'] + count['R'], n)} & "
            f"{pct(count['R'], count['P'] + count['R'])} & "
            f"{pct(count['P'] + 0.5 * count['R'], n)} \\\\"
        )
    lines.extend(
        (
            r"\bottomrule",
            r"\end{tabular}",
            r"\caption{Complete scored-task roster and one-shot outcome counts.",
            r"Pass, Rot, and WSS use the definitions in Section~\ref{sec:tables}.",
            r"Names are shortened only in the table; the artifact retains full IDs.}",
            r"\label{tab:supp-roster}",
            r"\end{table*}",
            "",
        )
    )

    model_counts = collections.defaultdict(collections.Counter)
    for (model, _), per in cells.items():
        model_counts[model].update(value["verdict"] for value in per.values())
    lines.extend(
        (
            r"\begin{table*}[t]",
            r"\centering\small",
            r"\setlength{\tabcolsep}{3.5pt}",
            r"\begin{tabular}{lrrrr}",
            r"\toprule",
            r"Model & $w=0$ & $w=\frac12$ & $w=1$ & Rot \\",
            r"\midrule",
        )
    )
    for model in sorted(model_counts, key=MODEL_ORDER.get):
        count = model_counts[model]
        n = sum(count.values())
        values = (
            100 * count["P"] / n,
            100 * (count["P"] + 0.5 * count["R"]) / n,
            100 * (count["P"] + count["R"]) / n,
        )
        lines.append(
            f"{esc(model)} & {values[0]:.1f} & {values[1]:.1f} & {values[2]:.1f} & "
            f"{pct(count['R'], count['P'] + count['R'])} \\\\"
        )
    lines.extend(
        (
            r"\bottomrule",
            r"\end{tabular}",
            r"\caption{Model-pooled weighted-solve sensitivity (percent).",
            r"$w=0$ is strict efficient pass rate; $w=1$ is functional success.}",
            r"\label{tab:supp-wss}",
            r"\end{table*}",
            "",
        )
    )

    magnitudes = json.loads((ROOT / "data/rot_magnitude.json").read_text())
    lines.extend(
        (
            r"\begin{table*}[t]",
            r"\centering\small",
            r"\begin{tabular}{lrrr}",
            r"\toprule",
            r"Task & Comparable gaps & Median & Range \\",
            r"\midrule",
        )
    )
    for row in magnitudes:
        name = TASK_META[row["task"]][0]
        lines.append(
            f"{esc(name)} & {row['n']} & {row['median']:.2f}$\\times$ & "
            f"{row['min']:.2f}--{row['max']:.2f}$\\times$ \\\\"
        )
    lines.extend(
        (
            r"\bottomrule",
            r"\end{tabular}",
            r"\caption{Cost-gap magnitude in multiples of each task's efficient",
            r"budget, for tasks whose oracle emits comparable candidate and budget",
            r"quantities. Counts can be smaller than the number of cost-gap cells",
            r"because some valid verdicts expose only a categorical threshold.}",
            r"\label{tab:supp-magnitude}",
            r"\end{table*}",
            "",
        )
    )

    lines.append("% BEGIN GENERATED CONTROLS")
    controls = json.loads((ROOT / "data/control_cell_index.json").read_text())
    # The released index keeps every control cell; the paper reports only these
    # configurations. Headers and the P/R/C tally follow the list, so dropping a
    # configuration here cannot leave a stale column or count behind.
    control_models = ["GPT-5.5 medium", "GPT-5.6 Luna max"]
    controls = [row for row in controls if row["model"] in control_models]
    control_tasks = sorted({row["task"] for row in controls})
    control_lookup = {
        (row["model"], row["task"]): verdict_code(row["verdict"]) for row in controls
    }
    lines.extend(
        (
            r"\begin{table*}[t]",
            r"\centering\small",
            r"\setlength{\tabcolsep}{3.0pt}",
            r"\begin{tabular}{l" + "c" * len(control_models) + "}",
            r"\toprule",
            "Post-cutoff task & " + " & ".join(control_models) + r" \\",
            r"\midrule",
        )
    )
    for task in control_tasks:
        short = (
            task.removeprefix("perfprep-")
            .removesuffix("-c26")
            .replace("-", " ")
        )
        lines.append(
            f"{esc(short)} & "
            + " & ".join(control_lookup[(model, task)] for model in control_models)
            + r" \\"
        )
    tally = " & ".join(
        "/".join(
            str(sum(1 for task in control_tasks if control_lookup[(model, task)] == code))
            for code in "PRC"
        )
        for model in control_models
    )
    lines.extend(
        (
            r"\midrule",
            f"P/R/C & {tally}" + r" \\",
            r"\bottomrule",
            r"\end{tabular}",
            r"\caption{Complete post-cutoff temporal-audit matrix. All changes",
            r"were merged after February 16, 2026; the controls are analyzed",
            r"separately and never enter the 442-cell scored grid.}",
            r"\label{tab:supp-controls}",
            r"\end{table*}",
            "",
        )
    )

    return "\n".join(lines) + "\n", missing


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--allow-incomplete", action="store_true")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "output/legacy_supplement_generated.tex",
    )
    args = parser.parse_args()
    text, missing = build_tex(args.allow_incomplete)
    results, controls = text.split("% BEGIN GENERATED CONTROLS\n", 1)
    outputs = {
        args.output: results,
        args.output.with_name(f"{args.output.stem}_controls.tex"): controls,
    }
    for path, content in outputs.items():
        path.write_text(content)
        print(f"wrote {path.relative_to(ROOT)}")
    print(f"{len(missing)} missing cells")


if __name__ == "__main__":
    main()
