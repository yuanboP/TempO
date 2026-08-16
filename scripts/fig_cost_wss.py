"""Cost against WSS: one polyline per model through its reasoning tiers.

Single-panel version of the cost figure, in the shape readers know from public
cost-vs-score plots: x is what one sweep costs, y is the score, and a line joins
the tiers of one model so the reader sees what buying more reasoning buys.

Input is data/cost_vs_score.json, produced by scripts/fig_cost.py from the run
artifacts (cost and verdict from the same trial). That file is scored on the
13-task first-wave pool, which is the pool where per-configuration spend is
vetted; Table 1 is scored on the 24-task merged pool, so WSS here is not the
same number as WSS there and the axis is labelled accordingly.

Grok-4.5 and Kimi-K3 are absent by construction: subscription-OAuth and
self-hosted endpoints bill outside per-call accounting, so their sweep cost is
unknown rather than zero.

Writes paper/figs/cost_wss.pdf (+ .svg).
"""
import json, os, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SRC = "data/cost_vs_score.json"
ORDER = ["medium", "high", "xhigh", "ultra", "max"]
FAM = {"GPT-5.6 Sol": "#1f5c99", "GPT-5.6 Terra": "#4a90c4", "GPT-5.6 Luna": "#89bcdc",
       "Claude Fable 5": "#8c3b13", "Claude Opus 5": "#c76a2e",
       "Claude Sonnet 5": "#e5a56b", "Claude Opus 4.8": "#8a8a8a"}
MARK = {"medium": "o", "high": "s", "xhigh": "^", "ultra": "D", "max": "v"}


def main():
    rows = json.load(open(SRC))
    by = collections.defaultdict(list)
    for r in rows:
        by[r["model"]].append(r)
    # the figure is about the trajectory across tiers, so a model scored at a
    # single tier has nothing to draw: drop it rather than plant a lone dot
    dropped = [m for m, rs in by.items() if len(rs) < 2]
    for m in dropped:
        del by[m]
    rows = [r for r in rows if r["model"] in by]

    fig, ax = plt.subplots(figsize=(3.4, 2.7))
    for mdl, rs in sorted(by.items()):
        rs = sorted(rs, key=lambda r: r["cost"])
        col = FAM.get(mdl, "#666666")
        ax.plot([r["cost"] for r in rs], [r["wss"] for r in rs], "-",
                color=col, lw=1.1, alpha=0.9, zorder=1)
        for r in rs:
            ax.plot(r["cost"], r["wss"], MARK.get(r["tier"], "o"), color=col,
                    ms=4.4, mec="white", mew=0.6, zorder=2)
        end = rs[-1]
        ax.annotate(mdl.replace("GPT-5.6 ", "").replace("Claude ", ""),
                    (end["cost"], end["wss"]), fontsize=5.4, color=col,
                    xytext=(4, -1), textcoords="offset points")

    ax.set_xscale("log")
    ax.set_xlabel("cost of one 13-task sweep (log)", fontsize=7)
    ax.set_ylabel("WSS (13-task pool)", fontsize=7)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:.0f}"))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.tick_params(labelsize=6)
    ax.grid(axis="y", lw=0.3, alpha=0.35)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    hand = [plt.Line2D([], [], ls="", marker=MARK[t], color="#555555", ms=4,
                       label=t) for t in ORDER if any(r["tier"] == t for r in rows)]
    ax.legend(handles=hand, fontsize=5.2, frameon=False, loc="lower right",
              ncol=2, handletextpad=0.3, columnspacing=0.8)
    fig.tight_layout(pad=0.3)
    os.makedirs("paper/figs", exist_ok=True)
    fig.savefig("paper/figs/cost_wss.pdf")
    fig.savefig("paper/figs/cost_wss.svg")

    span = max(r["cost"] for r in rows) / min(r["cost"] for r in rows)
    if dropped:
        print(f"dropped single-tier: {', '.join(sorted(dropped))}")
    print(f"{len(rows)} configurations, {len(by)} models -> paper/figs/cost_wss.pdf")
    print(f"cost span {span:.0f}x; WSS range "
          f"{min(r['wss'] for r in rows):.2f}-{max(r['wss'] for r in rows):.2f}")
    for mdl, rs in sorted(by.items()):
        rs = sorted(rs, key=lambda r: r["cost"])
        d = rs[-1]["wss"] - rs[0]["wss"]
        print(f"  {mdl:18} {len(rs)} tiers  ${rs[0]['cost']:.0f}->${rs[-1]['cost']:.0f}  "
              f"WSS {rs[0]['wss']:.2f}->{rs[-1]['wss']:.2f} ({d:+.2f})")


if __name__ == "__main__":
    main()
