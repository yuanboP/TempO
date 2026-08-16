"""Cost against WSS on the 17-task merged pool: one polyline per model through
its reasoning tiers.

Two sources, deliberately split so the figure can never contradict Table 1:

  WSS  comes from data/table_merged_standard.json, the canonical scoreboard the
       table itself is built from. It is not recomputed here.
  cost comes from the trials of the baseline jobs named in scripts/pool24_map.py
       -- one trial per task, summed over the pool and scaled to a full 17-task
       sweep when a cell's jobs cover fewer.

The mapping matters: matching jobs by name instead pulls in intervention arms
(sol-med-h10x, luna-med-h3), which score far better than baseline. Those jobs
are excluded by construction here.

Grok-4.5 and Kimi-K3 ran under subscription OAuth and a self-hosted endpoint,
so no per-call charge was recorded. Their sweep cost is computed from their own
token counts at the provider's published OpenRouter rate (scripts/token_cost.py)
-- the same list price every other row is billed at, applied to measured tokens.

Writes paper/figs/cost_wss24.pdf (+ .svg) and data/cost_vs_wss24.json.
"""
import glob, json, os, collections
from token_cost import sweep_cost as token_sweep_cost, PRICES
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CANON = "data/table_merged_standard.json"
ORDER = ["low", "medium", "high", "xhigh", "ultra", "max"]
# cells priced from measured tokens at published rates rather than a billed invoice
# kimi-cp-24* retired: its CLI dropped the effort flag, so those three "tiers"
# were one setting. Scored runs now come from the kimi-code harness.
IMPUTED = {("Kimi-K3", "low"): "kc24-low",
           ("Kimi-K3", "high"): "kc24-high",
           ("Kimi-K3", "max"): "kc24-max",
           ("Grok-4.5", "low"): "grok-low-24b",
           ("Grok-4.5", "medium"): "grok-medium-24b",
           ("Grok-4.5", "high"): "grok-high-24b"}
FAM = {"GPT-5.6 Sol": "#0b3d91", "GPT-5.6 Terra": "#3b82c4", "GPT-5.6 Luna": "#8ec6e6",
       "Claude Opus 5": "#c2410c", "Claude Fable 5": "#7c2d12",
       "Claude Sonnet 5": "#f0a868", "Claude Opus 4.8": "#9ca3af",
       "Kimi-K3": "#15803d", "Grok-4.5": "#6b21a8"}
MARK = {"low": "*", "medium": "o", "high": "s", "xhigh": "^", "ultra": "D", "max": "v"}


def sweep_cost():
    """(model, tier) -> (cost of one 17-task sweep, tasks with cost, tasks seen)."""
    cells = json.load(open("data/canonical_cell_index.json"))
    if len(cells) != 442:
        raise RuntimeError(f"canonical cell count is {len(cells)}, expected 442")
    grouped = collections.defaultdict(lambda: [0.0, 0, 0])
    for cell in cells:
        key = (cell["model"], cell["tier"])
        grouped[key][2] += 1
        try:
            result = json.load(open(os.path.join(cell["trial_path"], "result.json")))
            cost = (result.get("agent_result") or {}).get("cost_usd")
        except (OSError, ValueError):
            cost = None
        if cost:
            grouped[key][0] += cost
            grouped[key][1] += 1
    return {key: (total * 24 / ncost, ncost, nseen)
            for key, (total, ncost, nseen) in grouped.items() if ncost}


def main():
    canon = {(r["model"], r.get("tier")): r for r in json.load(open(CANON))}
    costs = sweep_cost()
    rows = []
    for key, (cost, ncost, nseen) in costs.items():
        if key in IMPUTED:
            continue
        c = canon.get(key)
        if not c or key[1] not in ORDER:
            continue
        rows.append({"model": key[0], "tier": key[1], "cost": cost,
                     "wss": c["wss"], "n": c["n"], "P": c["P"], "R": c["R"],
                     "C": c["C"], "cost_tasks": ncost})
    for key, job in IMPUTED.items():
        c = canon.get(key)
        n_seen = len(glob.glob(f"jobs/{job}/perfprep-*__*"))
        cost = token_sweep_cost(key[0], job, n_seen)
        if not (c and cost):
            continue
        rows.append({"model": key[0], "tier": key[1], "cost": cost,
                     "wss": c["wss"], "n": c["n"], "P": c["P"], "R": c["R"],
                     "C": c["C"], "cost_tasks": n_seen, "imputed": True})
    by = collections.defaultdict(list)
    for r in rows:
        by[r["model"]].append(r)
    dropped = [m for m, rs in by.items() if len(rs) < 2]
    for m in dropped:
        del by[m]
    rows = [r for r in rows if r["model"] in by]
    rows.sort(key=lambda r: (r["model"], ORDER.index(r["tier"])))
    json.dump(rows, open("data/cost_vs_wss24.json", "w"), indent=1)

    # Presentation layout: legend on top like public cost-vs-score charts, no
    # in-plot labels fighting the lines, no grid, generous type.
    plt.rcParams.update({
        "font.family": "Helvetica Neue",
        "axes.edgecolor": "#333333",
        "axes.linewidth": 0.9,
    })
    fig, ax = plt.subplots(figsize=(7.6, 5.0))
    order = sorted(by, key=lambda m: -max(r["wss"] for r in by[m]))
    for mdl in order:
        # order by reasoning tier: the line IS the effort trajectory, so it must
        # follow low->max, not the cost ranking (the two disagree for Grok/Kimi)
        rs = sorted(by[mdl], key=lambda r: ORDER.index(r["tier"]))
        col = FAM.get(mdl, "#666666")
        ax.plot([r["cost"] for r in rs], [r["wss"] for r in rs], "-",
                color=col, lw=2.0, alpha=0.95, zorder=2, solid_capstyle="round")
        ax.plot([r["cost"] for r in rs], [r["wss"] for r in rs], "o",
                color=col, ms=8.5, mec="white", mew=1.6, zorder=3)
        # mark where the trajectory starts so direction is readable
        ax.plot(rs[0]["cost"], rs[0]["wss"], "o", color="white",
                ms=3.4, zorder=4)
    ax.set_xscale("log")
    ax.set_xlabel("cost of one 17-task sweep (USD, log scale)", fontsize=12,
                  color="#333333", labelpad=9)
    ax.set_ylabel("WSS", fontsize=12, color="#333333", labelpad=9)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xticks([5, 10, 20, 50, 100])
    ax.tick_params(axis="both", labelsize=11, colors="#333333", length=4)
    ax.tick_params(axis="x", which="minor", length=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.margins(x=0.10, y=0.14)
    hand = [plt.Line2D([], [], ls="", marker="o", ms=8, mec="white", mew=1.2,
                       color=FAM.get(m, "#666666"), label=m) for m in order]
    ax.legend(handles=hand, fontsize=11, frameon=False, ncol=3,
              loc="lower center", bbox_to_anchor=(0.5, 1.01),
              handletextpad=0.4, columnspacing=1.6, labelcolor="#333333")
    fig.tight_layout()
    os.makedirs("paper/figs", exist_ok=True)
    fig.savefig("paper/figs/cost_wss24.pdf", bbox_inches="tight")
    fig.savefig("paper/figs/cost_wss24.svg", bbox_inches="tight")
    fig.savefig("paper/figs/cost_wss24.png", dpi=220, bbox_inches="tight")

    if dropped:
        print(f"dropped single-tier: {', '.join(sorted(dropped))}")
    span = max(r["cost"] for r in rows) / min(r["cost"] for r in rows)
    print(f"{len(rows)} configurations, {len(by)} models -> paper/figs/cost_wss24.pdf")
    print(f"cost span {span:.0f}x")
    for mdl, rs in sorted(by.items()):
        rs = sorted(rs, key=lambda r: r["cost"])
        d = rs[-1]["wss"] - rs[0]["wss"]
        cov = min(r["cost_tasks"] for r in rs)
        print(f"  {mdl:18}{len(rs)} tiers  ${rs[0]['cost']:6.0f}->${rs[-1]['cost']:6.0f}  "
              f"WSS {rs[0]['wss']:.2f}->{rs[-1]['wss']:.2f} ({d:+.2f})  "
              f"cost from >={cov}/24 tasks"
              + ("  [token-priced]" if any(r.get("imputed") for r in rs) else ""))


if __name__ == "__main__":
    main()
