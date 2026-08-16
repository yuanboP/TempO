#!/usr/bin/env python3
"""Generate the final, data-checked supplementary figures for RotCodeBench."""

from __future__ import annotations

import collections
import json
import subprocess
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch, PathPatch, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "output/artifact-staging/data"
FIGS = ROOT / "paper/figs"

INK = "#19324A"
MUTED = "#62758A"
GRID = "#DCE5EC"
PALE = "#F5F8FA"
EFFICIENT = "#167D9A"
GAP = "#E38A3B"
INCORRECT = "#9AA8B4"

TASKS = [
    ("celery-gevent-terminate", "Celery terminate"),
    ("cement-file-log", "Cement file log"),
    ("cement-generate-vars", "Cement variables"),
    ("composer-search", "Composer search"),
    ("crystal-pg-codec-lookup", "Crystal PG codec"),
    ("ibis-pyarrow-dataset", "Ibis Dataset"),
    ("lodash-by-iteratee", "Lodash iteratees"),
    ("redis-client-unblock", "Redis unblock"),
    ("sphinx-type-alias-xref", "Sphinx aliases"),
    ("aiohttp-parser-middleware", "Aiohttp parser"),
    ("cli-project-item-field-columns", "GitHub CLI fields"),
    ("cpp-httplib-static-validators", "cpp-httplib ETags"),
    ("elysia-nested-multipart", "Elysia multipart"),
    ("fiber-binding-source-order", "Fiber binding"),
    ("openmetadata-openlineage-symlink-resolution", "OpenMetadata links"),
    ("sglang-reasoning-usage", "SGLang usage"),
    ("taskflow-task-priorities", "Taskflow priorities"),
]
MODEL_ORDER = [
    "GPT-5.6 Sol",
    "GPT-5.6 Terra",
    "GPT-5.6 Luna",
    "Claude Fable 5",
    "Claude Opus 5",
    "Claude Sonnet 5",
    "Kimi-K3",
    "Grok-4.5",
]
MODEL_SHORT = {
    "GPT-5.6 Sol": "Sol",
    "GPT-5.6 Terra": "Terra",
    "GPT-5.6 Luna": "Luna",
    "Claude Fable 5": "Fable",
    "Claude Opus 5": "Opus",
    "Claude Sonnet 5": "Sonnet",
    "Kimi-K3": "Kimi",
    "Grok-4.5": "Grok",
}
TIER_ORDER = ["low", "medium", "high", "xhigh", "ultra", "max"]
TIER_SHORT = {
    "low": "L",
    "medium": "M",
    "high": "H",
    "xhigh": "X",
    "ultra": "U",
    "max": "Max",
}

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8,
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK,
        "axes.titlecolor": INK,
        "xtick.color": MUTED,
        "ytick.color": INK,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "savefig.facecolor": "white",
    }
)


def load_json(path: Path):
    with path.open() as stream:
        return json.load(stream)


def save(fig: plt.Figure, name: str) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    target = FIGS / f"{name}.pdf"
    with tempfile.TemporaryDirectory(prefix=f"{name}-", dir=FIGS) as temp:
        source = Path(temp) / "source.pdf"
        fig.savefig(source, bbox_inches="tight", pad_inches=0.025)
        subprocess.run(
            [
                "gs",
                "-q",
                "-dBATCH",
                "-dNOPAUSE",
                "-sDEVICE=pdfwrite",
                "-dNoOutputFonts",
                "-dCompatibilityLevel=1.5",
                f"-sOutputFile={target}",
                str(source),
            ],
            check=True,
        )
    fig.savefig(
        FIGS / f"{name}.png",
        bbox_inches="tight",
        pad_inches=0.025,
        dpi=260,
    )
    plt.close(fig)
    print(f"wrote paper/figs/{name}.pdf (fonts outlined)")


def oracle_calibration() -> None:
    # Ratios are normalized by the final candidate budget. Taskflow plots the
    # branch-count signal and uses the conservative control endpoints.
    rows = [
        ("Celery terminate", 2_000 / 20_000, 1_000_000 / 20_000),
        ("Cement file log", 1 / 10, 1_000 / 10),
        ("Cement variables", 1.7e6 / 8.5e6, 60e6 / 8.5e6),
        ("Composer search", 1 / 8, 48 / 8),
        ("Crystal PG codec", 5_000 / 500_000, 25e6 / 500_000),
        ("Ibis Dataset", 30 / 150, 750 / 150),
        ("Lodash iteratees", 400_000 / 2e6, 25_000_250_000 / 2e6),
        ("Sphinx aliases", 0, 2.02e6 / 4_040),
        ("Aiohttp parser", 8 / 40, 400 / 40),
        ("GitHub CLI fields", 2 / 3, 18 / 3),
        ("cpp-httplib ETags", 0, 12),
        ("Elysia multipart", 0, 64 / 4),
        ("Fiber binding", 47 / 330, 1_996 / 330),
        ("OpenMetadata links", 8 / 30, 192 / 30),
        ("SGLang usage", 128 / 640, 8_384 / 640),
        ("Taskflow priorities", 5_000 / 240_000, 500_000 / 240_000),
    ]
    if len(rows) != 16 or any(c > 1 or n < 1 for _, c, n in rows):
        raise SystemExit("oracle-calibration population or threshold drift")

    fig = plt.figure(figsize=(7.15, 4.95))
    grid = fig.add_gridspec(2, 1, height_ratios=[7.2, 1.18], hspace=0.32)
    ax = fig.add_subplot(grid[0])
    zero_anchor = 0.0035
    yvals = np.arange(len(rows))[::-1]
    for y, (label, careful, naive) in zip(yvals, rows):
        if y % 2 == 0:
            ax.axhspan(y - 0.46, y + 0.46, color=PALE, zorder=0)
        cplot = zero_anchor if careful == 0 else careful
        ax.plot([cplot, naive], [y, y], color="#9DB0BE", lw=1.5, zorder=2)
        ax.scatter(
            cplot,
            y,
            s=32,
            facecolor=EFFICIENT,
            edgecolor="white",
            linewidth=0.65,
            zorder=4,
        )
        ax.scatter(
            naive,
            y,
            s=35,
            marker="D",
            facecolor=GAP,
            edgecolor="white",
            linewidth=0.65,
            zorder=4,
        )
    ax.axvline(1, color=INK, lw=1.05, ls=(0, (3.2, 2.2)), zorder=1)
    ax.set_xscale("log")
    ax.set_xlim(0.0024, 31_000)
    ax.set_ylim(-0.65, len(rows) - 0.35)
    ax.set_yticks(yvals)
    ax.set_yticklabels([r[0] for r in rows], fontsize=7.1)
    ax.set_xticks([zero_anchor, 0.01, 0.1, 1, 10, 100, 1_000, 10_000])
    ax.set_xticklabels(
        ["0", "0.01x", "0.1x", "1x\nbudget", "10x", "100x", "1kx", "10kx"]
    )
    ax.tick_params(axis="both", length=0, pad=3)
    ax.grid(axis="x", color=GRID, lw=0.6, zorder=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_title(
        "A  Two-sided oracle calibration",
        loc="left",
        fontsize=9.8,
        weight="bold",
        pad=7,
    )
    ax.legend(
        handles=[
            Line2D(
                [0],
                [0],
                marker="o",
                color="none",
                markerfacecolor=EFFICIENT,
                markeredgecolor="white",
                markersize=6.5,
                label="careful control",
            ),
            Line2D(
                [0],
                [0],
                marker="D",
                color="none",
                markerfacecolor=GAP,
                markeredgecolor="white",
                markersize=5.5,
                label="naive control",
            ),
        ],
        frameon=False,
        ncol=2,
        loc="lower right",
        bbox_to_anchor=(1.005, 1.01),
        fontsize=7,
        handletextpad=0.25,
        columnspacing=1,
    )

    band = fig.add_subplot(grid[1])
    band.set_xlim(0, 22)
    band.set_ylim(0, 1)
    band.add_patch(Rectangle((0, 0.3), 3, 0.38, facecolor=EFFICIENT, alpha=0.92))
    band.add_patch(Rectangle((3, 0.3), 12, 0.38, facecolor="#E9EFF3"))
    band.add_patch(Rectangle((15, 0.3), 7, 0.38, facecolor=GAP, alpha=0.92))
    band.text(1.5, 0.49, "PASS <=3x", ha="center", va="center", color="white", weight="bold", fontsize=7)
    band.text(9, 0.49, "indeterminate guard band", ha="center", va="center", color=MUTED, fontsize=7)
    band.text(18.5, 0.49, "GAP >=15x", ha="center", va="center", color="white", weight="bold", fontsize=7)
    band.set_title(
        "B  Redis timing-growth oracle",
        loc="left",
        fontsize=8.4,
        weight="bold",
        pad=0,
    )
    band.text(22, 0.02, "latency growth", ha="right", va="bottom", color=MUTED, fontsize=6.7)
    band.axis("off")
    save(fig, "supp_oracle_calibration")


def verdict_matrices(cells: list[dict]) -> None:
    if len(cells) != 442:
        raise SystemExit(f"verdict matrices expected 442 cells, found {len(cells)}")
    counts = collections.Counter(r["verdict"] for r in cells)
    if counts != collections.Counter({"P": 201, "R": 148, "C": 93}):
        raise SystemExit(f"verdict matrices outcome drift: {dict(counts)}")

    configs = []
    for model in MODEL_ORDER:
        tiers = {r["tier"] for r in cells if r["model"] == model}
        configs.extend((model, tier) for tier in TIER_ORDER if tier in tiers)
    if len(configs) != 26:
        raise SystemExit(
            f"verdict matrices expected 26 configurations, found {len(configs)}"
        )
    lookup = {(r["task"], r["model"], r["tier"]): r["verdict"] for r in cells}
    if len(lookup) != 442:
        raise SystemExit("verdict matrices contain duplicate task/configuration cells")
    if {r["task"] for r in cells} != {task for task, _ in TASKS}:
        raise SystemExit("verdict matrices task roster drift")

    palette = {"P": "#238A3B", "R": "#F2C62E", "C": "#941F26"}
    model_palette = {
        "GPT-5.6 Sol": "#D56C34",
        "GPT-5.6 Terra": "#329597",
        "GPT-5.6 Luna": "#5279B6",
        "Claude Fable 5": "#A85CA0",
        "Claude Opus 5": "#7758A8",
        "Claude Sonnet 5": "#B15A7D",
        "Kimi-K3": "#5B9E52",
        "Grok-4.5": "#CA7D36",
    }
    for panel, task_group in enumerate((TASKS[:9], TASKS[9:]), 1):
        fig, ax = plt.subplots(figsize=(7.15, 4.25))
        fig.subplots_adjust(left=0.205, right=0.952, top=0.66, bottom=0.205)
        group_counts = collections.Counter(
            lookup[(task, *config)] for task, _ in task_group for config in configs
        )

        offset = 0
        for model in MODEL_ORDER:
            width = sum(m == model for m, _ in configs)
            if offset:
                ax.axvline(offset, color="#D8E2E8", lw=0.85, zorder=4)
            offset += width

        for yi, (task, _) in enumerate(task_group):
            row_counts = collections.Counter()
            for xi, config in enumerate(configs):
                verdict = lookup[(task, *config)]
                row_counts[verdict] += 1
                ax.add_patch(
                    Rectangle(
                        (xi, yi),
                        1,
                        1,
                        facecolor=palette[verdict],
                        edgecolor="none",
                        zorder=3,
                    )
                )
                ax.text(
                    xi + 0.5,
                    yi + 0.5,
                    verdict,
                    ha="center",
                    va="center",
                    color="#18354A" if verdict == "R" else "white",
                    fontsize=5.4,
                    weight="bold",
                    zorder=4,
                )
            ax.text(
                len(configs) + 0.38,
                yi + 0.5,
                f'{row_counts["P"]}/{row_counts["R"]}/{row_counts["C"]}',
                ha="left",
                va="center",
                color=INK,
                fontsize=6.2,
                weight="bold",
            )
            if yi:
                ax.axhline(yi, color="white", lw=0.52, alpha=0.58, zorder=4)

        ax.set_xlim(0, len(configs) + 3.7)
        ax.set_ylim(len(task_group), 0)
        ax.set_yticks(np.arange(len(task_group)) + 0.5)
        ax.set_yticklabels(
            [label for _, label in task_group],
            fontsize=7,
        )
        ax.set_xticks(np.arange(len(configs)) + 0.5)
        ax.set_xticklabels(
            [f"{MODEL_SHORT[model]} {TIER_SHORT[tier]}" for model, tier in configs],
            fontsize=6.1,
            rotation=54,
            ha="left",
            rotation_mode="anchor",
        )
        ax.xaxis.tick_top()
        ax.tick_params(axis="x", length=0, pad=3)
        ax.tick_params(axis="y", length=0, pad=2)
        for tick, (model, _) in zip(ax.get_xticklabels(), configs):
            tick.set_color(model_palette[model])
            tick.set_weight("bold")
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.plot([0, len(configs)], [0, 0], color=INK, lw=0.85, zorder=5)
        ax.plot(
            [0, len(configs)],
            [len(task_group), len(task_group)],
            color=INK,
            lw=0.85,
            zorder=5,
        )
        ax.plot([0, 0], [0, len(task_group)], color=INK, lw=0.85, zorder=5)
        ax.plot(
            [len(configs), len(configs)],
            [0, len(task_group)],
            color=INK,
            lw=0.85,
            zorder=5,
        )

        first, last = (1, 9) if panel == 1 else (10, 17)
        fig.text(
            0.5,
            0.975,
            f"Cell-level verdicts: tasks {first}-{last}",
            ha="center",
            va="top",
            fontsize=10.7,
            weight="bold",
            color=INK,
        )
        fig.text(
            0.5,
            0.934,
            f"{len(task_group)} tasks x 26 model-effort configurations",
            ha="center",
            va="top",
            fontsize=7.4,
            color=MUTED,
        )
        ax.text(
            len(configs) + 0.38,
            -0.2,
            "P/R/C",
            ha="left",
            va="bottom",
            fontsize=6.3,
            weight="bold",
            color=INK,
            clip_on=False,
        )
        fig.legend(
            handles=[
                Patch(
                    facecolor=palette["P"],
                    label=f'P efficient ({group_counts["P"]})',
                ),
                Patch(
                    facecolor=palette["R"],
                    label=f'R cost gap ({group_counts["R"]})',
                ),
                Patch(
                    facecolor=palette["C"],
                    label=f'C incorrect ({group_counts["C"]})',
                ),
            ],
            loc="lower center",
            bbox_to_anchor=(0.5, 0.082),
            frameon=False,
            ncol=3,
            fontsize=7.1,
            handlelength=1.15,
            columnspacing=1.15,
        )
        fig.legend(
            handles=[
                Patch(facecolor=model_palette[model], label=MODEL_SHORT[model])
                for model in MODEL_ORDER
            ],
            loc="lower center",
            bbox_to_anchor=(0.5, 0.008),
            frameon=False,
            ncol=8,
            fontsize=6.2,
            handlelength=0.8,
            handletextpad=0.32,
            columnspacing=0.72,
        )
        save(fig, f"supp_verdict_matrix_{panel}")


def coding_panel(failure: dict, success: dict) -> None:
    fail_rows = failure["primary"]
    pass_rows = success["primary"]
    fd = collections.Counter(r["code"] for r in fail_rows)
    pd = collections.Counter(r["code"] for r in pass_rows)
    if len(fail_rows) != 148 or fd != collections.Counter({"F1": 1, "F2": 145, "F3": 2}):
        raise SystemExit(f"failure-code population drift: {len(fail_rows)} {dict(fd)}")
    if len(pass_rows) != 199 or pd != collections.Counter({"P1": 22, "P2": 6, "P3": 166, "P4": 5}):
        raise SystemExit(f"success-code population drift: {len(pass_rows)} {dict(pd)}")

    specs = [
        (
            fail_rows,
            ["F1", "F2", "F3", "F4"],
            {"F1": "#C65D60", "F2": "#E38A3B", "F3": "#8A68A8", "F4": "#6F7D89"},
            "A  Cost-gap trajectories",
            "F1 not reached",
            "F2 reached, not connected",
            "F3 accepted cost",
            "F4 abandoned plan",
        ),
        (
            pass_rows,
            ["P1", "P2", "P3", "P4"],
            {"P1": "#167D9A", "P2": "#54A7B1", "P3": "#B6C5CE", "P4": "#7564A7"},
            "B  Efficient trajectories",
            "P1 planned",
            "P2 revised",
            "P3 local idiom",
            "P4 checked later",
        ),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(7.18, 3.56))
    labels = ["All"] + MODEL_ORDER
    y = np.arange(len(labels))[::-1]
    for ax, spec in zip(axes, specs):
        rows, codes, palette, title, *legend_labels = spec
        count_columns = [110.5, 123.5, 136.5, 149.5]
        for yi, model in zip(y, labels):
            selected = rows if model == "All" else [r for r in rows if r["model"] == model]
            count = collections.Counter(r["code"] for r in selected)
            n = len(selected)
            left = 0
            row_color = "#EDF3F6" if model == "All" else ("#F7F9FB" if yi % 2 == 0 else "white")
            ax.axhspan(yi - 0.39, yi + 0.39, color=row_color, zorder=0)
            ax.barh(
                yi,
                100,
                height=0.55,
                color="#E8EEF2",
                edgecolor="none",
                zorder=1,
            )
            for code in codes:
                width = 100 * count[code] / n if n else 0
                ax.barh(
                    yi,
                    width,
                    left=left,
                    height=0.55,
                    color=palette[code],
                    edgecolor="white",
                    linewidth=0.7,
                    zorder=2,
                )
                left += width
            dominant = max(codes, key=lambda code: count[code])
            dominant_share = 100 * count[dominant] / n if n else 0
            if dominant_share >= 28:
                dominant_left = sum(
                    100 * count[code] / n for code in codes[: codes.index(dominant)]
                )
                ax.text(
                    dominant_left + dominant_share / 2,
                    yi,
                    f"{dominant_share:.0f}%",
                    ha="center",
                    va="center",
                    fontsize=6.25,
                    color=INK if dominant == "P3" else "white",
                    weight="bold",
                    zorder=3,
                )
            for xpos, code in zip(count_columns, codes):
                value = count[code]
                count_color = "#617988" if code == "P3" else palette[code]
                ax.text(
                    xpos,
                    yi,
                    str(value) if value else "\u2013",
                    ha="center",
                    va="center",
                    fontsize=6.3,
                    color=count_color if value else "#A6B4BE",
                    weight="bold" if value else "normal",
                    zorder=4,
                )
        ax.axvline(104, color="#CCD8E1", lw=0.75, zorder=3)
        ax.text(
            130,
            len(labels) - 0.14,
            "CATEGORY COUNTS",
            ha="center",
            va="bottom",
            fontsize=5.65,
            color=MUTED,
            weight="bold",
        )
        for xpos, code in zip(count_columns, codes):
            header_color = "#617988" if code == "P3" else palette[code]
            ax.text(
                xpos,
                len(labels) - 0.52,
                code,
                ha="center",
                va="bottom",
                fontsize=6.1,
                color=header_color,
                weight="bold",
            )
        for xpos in [117, 130, 143]:
            ax.plot(
                [xpos, xpos],
                [-0.38, len(labels) - 0.62],
                color="#E0E8ED",
                lw=0.48,
                zorder=1,
            )
        ax.set_xlim(0, 156)
        ax.set_ylim(-0.56, len(labels) + 0.38)
        ax.set_yticks(y)
        ax.set_yticklabels(
            [
                f"{'All' if model == 'All' else MODEL_SHORT[model]}  {len(rows) if model == 'All' else sum(r['model'] == model for r in rows)}"
                for model in labels
            ],
            fontsize=6.8,
        )
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xticklabels(["0", "25", "50", "75", "100%"], fontsize=6.6)
        ax.tick_params(axis="x", length=0, pad=2)
        ax.tick_params(axis="y", length=0, pad=3)
        ax.set_title(title, loc="left", fontsize=9.4, weight="bold", pad=7)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.legend(
            handles=[
                Patch(facecolor=palette[code], label=label)
                for code, label in zip(codes, legend_labels)
            ],
            loc="upper left",
            bbox_to_anchor=(-0.015, -0.065),
            ncol=2,
            frameon=False,
            fontsize=6.5,
            handlelength=1,
            columnspacing=0.8,
        )
    fig.subplots_adjust(wspace=0.34)
    save(fig, "supp_coding_panel")


def intervention_flow(intervention: dict) -> None:
    pairs = intervention["pairs"]
    if len(pairs) != 102:
        raise SystemExit(f"intervention expected 102 pairs, found {len(pairs)}")
    matrix = collections.Counter((r["baseline"], r["invariant_stated"]) for r in pairs)
    expected = {
        ("P", "P"): 36,
        ("P", "R"): 0,
        ("P", "C"): 9,
        ("R", "P"): 28,
        ("R", "R"): 4,
        ("R", "C"): 6,
        ("C", "P"): 4,
        ("C", "R"): 2,
        ("C", "C"): 13,
    }
    if dict(matrix) != {k: v for k, v in expected.items() if v}:
        raise SystemExit(f"intervention transition drift: {dict(matrix)}")

    order = ["P", "R", "C"]
    colors = {"P": EFFICIENT, "R": GAP, "C": INCORRECT}
    names = {"P": "efficient", "R": "cost gap", "C": "incorrect"}
    left_counts = {src: sum(expected[(src, dst)] for dst in order) for src in order}
    right_counts = {dst: sum(expected[(src, dst)] for src in order) for dst in order}

    def positions(counts):
        usable, gap = 0.85, 0.026
        cursor = 0.96
        out = {}
        for key in order:
            height = usable * counts[key] / 102
            out[key] = (cursor - height, cursor)
            cursor -= height + gap
        return out

    left = positions(left_counts)
    right = positions(right_counts)
    left_cursor = {key: left[key][0] for key in order}
    right_cursor = {key: right[key][0] for key in order}
    scale = 0.85 / 102

    fig, ax = plt.subplots(figsize=(7.08, 3.25))
    x0, x1 = 0.22, 0.79
    for src in order:
        for dst in order:
            n = expected[(src, dst)]
            if not n:
                continue
            height = n * scale
            sy0 = left_cursor[src]
            sy1 = sy0 + height
            ty0 = right_cursor[dst]
            ty1 = ty0 + height
            left_cursor[src] = sy1
            right_cursor[dst] = ty1
            verts = [
                (x0, sy0),
                (0.42, sy0),
                (0.58, ty0),
                (x1, ty0),
                (x1, ty1),
                (0.58, ty1),
                (0.42, sy1),
                (x0, sy1),
                (x0, sy0),
            ]
            codes = [
                MplPath.MOVETO,
                MplPath.CURVE4,
                MplPath.CURVE4,
                MplPath.CURVE4,
                MplPath.LINETO,
                MplPath.CURVE4,
                MplPath.CURVE4,
                MplPath.CURVE4,
                MplPath.CLOSEPOLY,
            ]
            ax.add_patch(
                PathPatch(
                    MplPath(verts, codes),
                    facecolor=colors[src],
                    edgecolor="white",
                    linewidth=0.65,
                    alpha=0.58,
                )
            )
            if n >= 6:
                label_x = {
                    ("P", "P"): 0.38,
                    ("P", "C"): 0.64,
                    ("R", "P"): 0.62,
                    ("R", "C"): 0.4,
                    ("C", "C"): 0.53,
                }.get((src, dst), 0.5)
                t = (label_x - x0) / (x1 - x0)
                source_mid = (sy0 + sy1) / 2
                target_mid = (ty0 + ty1) / 2
                label_y = (1 - t) * source_mid + t * target_mid
                ax.text(
                    label_x,
                    label_y,
                    str(n),
                    ha="center",
                    va="center",
                    fontsize=7.3,
                    color=INK,
                    weight="bold",
                )

    for side, pos, counts in (
        ("request alone", left, left_counts),
        ("+ invariant", right, right_counts),
    ):
        bar_x = 0.165 if side == "request alone" else 0.79
        text_x = 0.143 if side == "request alone" else 0.867
        align = "right" if side == "request alone" else "left"
        for key in order:
            y0, y1 = pos[key]
            ax.add_patch(
                Rectangle(
                    (bar_x, y0),
                    0.055,
                    y1 - y0,
                    facecolor=colors[key],
                    edgecolor="white",
                    linewidth=0.8,
                )
            )
            ax.text(
                text_x,
                (y0 + y1) / 2,
                f'{names[key]}  {counts[key]}',
                ha=align,
                va="center",
                fontsize=7.4,
                color=INK,
                weight="bold",
            )
        ax.text(
            bar_x + 0.0275,
            1.015,
            side,
            ha="center",
            va="bottom",
            fontsize=8.1,
            color=INK,
            weight="bold",
        )

    ax.text(
        0.5,
        -0.09,
        "102 paired cells   |   28 cost-gap -> efficient   |   0 efficient -> cost-gap",
        ha="center",
        va="center",
        fontsize=7.8,
        color=INK,
        weight="bold",
    )
    ax.set_title(
        "Outcome migration when the invariant is stated",
        loc="left",
        fontsize=9.8,
        weight="bold",
        pad=7,
    )
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.13, 1.06)
    ax.axis("off")
    save(fig, "supp_intervention_flow")


def selected_patch_pairs(cells: list[dict], intervention: dict) -> None:
    selected = load_json(ROOT / "data/selected_patch_pairs.json")
    pairs = selected["pairs"]
    expected = [
        ("crystal-pg-codec-lookup", "Claude Opus 5", "medium"),
        ("taskflow-task-priorities", "Claude Sonnet 5", "medium"),
        ("aiohttp-parser-middleware", "Claude Opus 5", "medium"),
    ]
    if selected.get("schema_version") != 1 or [
        (pair["task"], pair["model"], pair["tier"]) for pair in pairs
    ] != expected:
        raise SystemExit("selected patch-pair roster drift")

    canonical = {
        (row["task"], row["model"], row["tier"], row["trial_path"]):
        row["verdict"]
        for row in cells
    }
    transitions = {
        (row["task"], row["model"], row["tier"]):
        (row["baseline"], row["invariant_stated"])
        for row in intervention["pairs"]
    }
    for pair in pairs:
        key = (pair["task"], pair["model"], pair["tier"])
        if (
            canonical.get((*key, pair["baseline"]["trial"])) != "R"
            or transitions.get(key) != ("R", "P")
            or pair["baseline"]["verdict"] != "R"
            or pair["efficient"]["verdict"] != "P"
        ):
            raise SystemExit(f"selected patch-pair verdict drift: {key!r}")

    fig, ax = plt.subplots(figsize=(7.16, 6.38))
    fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.text(
        0.018,
        0.984,
        "Where the cost changes: three matched patch contrasts",
        ha="left",
        va="top",
        fontsize=10.5,
        color=INK,
        weight="bold",
    )
    ax.text(
        0.018,
        0.955,
        "Same model and effort in each row  |  request alone vs. request + invariant",
        ha="left",
        va="top",
        fontsize=7.2,
        color=MUTED,
    )

    row_top = 0.915
    row_height = 0.286
    card_gap = 0.012
    card_width = (0.964 - card_gap) / 2
    left = 0.018
    for index, pair in enumerate(pairs):
        top = row_top - index * row_height
        ax.text(
            left,
            top,
            f"{'ABC'[index]}  {pair['label']}",
            ha="left",
            va="top",
            fontsize=8.5,
            color=INK,
            weight="bold",
        )
        ax.text(
            0.982,
            top,
            f"{pair['model']} / {pair['tier']}",
            ha="right",
            va="top",
            fontsize=7,
            color=MUTED,
            weight="bold",
        )
        card_top = top - 0.026
        card_height = 0.236
        for side_index, (name, color, background) in enumerate(
            (
                ("baseline", GAP, "#FFF8F2"),
                ("efficient", EFFICIENT, "#F1F8FA"),
            )
        ):
            item = pair[name]
            x = left + side_index * (card_width + card_gap)
            y = card_top - card_height
            ax.add_patch(
                FancyBboxPatch(
                    (x, y),
                    card_width,
                    card_height,
                    boxstyle="round,pad=0.004,rounding_size=0.006",
                    facecolor=background,
                    edgecolor="#D7E2E9",
                    linewidth=0.75,
                )
            )
            ax.add_patch(
                Rectangle(
                    (x, card_top - 0.024),
                    card_width,
                    0.024,
                    facecolor=color,
                    edgecolor="none",
                )
            )
            badge = "R  COST GAP" if name == "baseline" else "P  EFFICIENT"
            trial = item["trial"].rsplit("__", 1)[-1]
            ax.text(
                x + 0.009,
                card_top - 0.012,
                badge,
                ha="left",
                va="center",
                fontsize=6.75,
                color="white",
                weight="bold",
            )
            ax.text(
                x + card_width - 0.009,
                card_top - 0.012,
                f"...{trial}",
                ha="right",
                va="center",
                fontsize=6.45,
                color="white",
                family="DejaVu Sans Mono",
            )
            ax.text(
                x + 0.01,
                card_top - 0.035,
                item["file"],
                ha="left",
                va="top",
                fontsize=5.8,
                color=MUTED,
                family="DejaVu Sans Mono",
            )
            ax.text(
                x + 0.01,
                card_top - 0.055,
                "\n".join(item["excerpt"]),
                ha="left",
                va="top",
                fontsize=6.18,
                color="#213647",
                family="DejaVu Sans Mono",
                linespacing=1.14,
            )
            ax.plot(
                [x + 0.009, x + card_width - 0.009],
                [y + 0.027, y + 0.027],
                color="#D7E2E9",
                lw=0.62,
            )
            ax.text(
                x + 0.01,
                y + 0.014,
                item["metric"],
                ha="left",
                va="center",
                fontsize=6.25,
                color=color,
                weight="bold",
            )
    ax.text(
        0.982,
        0.014,
        "Exact trial IDs, paths, excerpts, and verifier summaries ship in data/selected_patch_pairs.json",
        ha="right",
        va="bottom",
        fontsize=6.15,
        color=MUTED,
    )
    save(fig, "supp_selected_patch_pairs")


def main() -> None:
    cells = load_json(DATA / "canonical_cell_index.json")
    failure = load_json(DATA / "analysis/failure_stage_coding.json")
    success = load_json(DATA / "analysis/efficient_path_coding.json")
    intervention = load_json(DATA / "analysis/localized_intervention.json")
    oracle_calibration()
    verdict_matrices(cells)
    coding_panel(failure, success)
    intervention_flow(intervention)
    selected_patch_pairs(cells, intervention)


if __name__ == "__main__":
    main()
