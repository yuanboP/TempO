"""Does raising reasoning effort reduce rot? (paper RQ3)

Each system is compared against itself: its lowest verified tier versus each
higher tier, full-coverage cells only, within model and scaffold. This includes
the two Kimi-K3 low-anchor comparisons. Ties count in the denominator but not
the numerator, matching the submitted paper.
"""
import collections
import json
import math


ORDER = ["low", "medium", "high", "xhigh", "ultra", "max"]

rows = [
    row for row in json.load(open("data/table_merged_standard.json"))
    if row["n"] >= 17
]
by_model = collections.defaultdict(dict)
for row in rows:
    by_model[row["model"]][row["tier"]] = row


def rot(row):
    return row["R"] / (row["P"] + row["R"])


def sign_test(deltas):
    better = sum(delta > 0 for delta in deltas)
    total = len(deltas)
    probability = (
        2 * sum(math.comb(total, i) for i in range(better, total + 1))
        / 2 ** total
    )
    return better, total, min(probability, 1.0)


pairs = []
ladder_deltas = []
base_cells = []
higher_cells = []
for model in sorted(by_model):
    tiers = by_model[model]
    available = [tier for tier in ORDER if tier in tiers]
    if len(available) < 2:
        continue
    base_tier = available[0]
    base = rot(tiers[base_tier])
    higher = []
    base_cells.append(tiers[base_tier])
    for tier in available[1:]:
        value = rot(tiers[tier])
        higher.append(value)
        higher_cells.append(tiers[tier])
        pairs.append((model, f"{base_tier}-{tier}", base - value))
    ladder_deltas.append(base - sum(higher) / len(higher))

print(f"{'model':17}{'pair':14}{'rot delta':>18}")
for model, tier_pair, delta in pairs:
    print(f"  {model:15}{tier_pair:14}{delta:>+17.0%}")

better, total, probability = sign_test([delta for _, _, delta in pairs])
mean = sum(delta for _, _, delta in pairs) / total
ties = sum(delta == 0 for _, _, delta in pairs)
print(
    f"\npaired: higher tier better in {better}/{total} comparisons, "
    f"{ties} ties, mean {mean:+.1%}, sign test p={probability:.4f}"
)

ladder_better = sum(delta > 0 for delta in ladder_deltas)
print(
    f"by model (mean of higher tiers): "
    f"{ladder_better}/{len(ladder_deltas)} ladders improve"
)


def pooled_rot(cells):
    efficient = sum(cell["P"] for cell in cells)
    cost_gap = sum(cell["R"] for cell in cells)
    return cost_gap / (efficient + cost_gap)


print(
    f"unpaired pool: lowest {pooled_rot(base_cells):.0%} vs "
    f"higher {pooled_rot(higher_cells):.0%}"
)
floor = min(
    (rot(row), model, tier)
    for model, tiers in by_model.items()
    for tier, row in tiers.items()
)
print(
    f"floor: the least-rotting configuration is "
    f"{floor[1]} / {floor[2]} at {floor[0]:.0%}"
)

expected = (15, 18, 2, 0.104, 0.0075, 6, 8)
observed = (
    better,
    total,
    ties,
    round(mean, 3),
    round(probability, 4),
    ladder_better,
    len(ladder_deltas),
)
print("\nDRIFT vs the numbers in the paper:", "none" if observed == expected else observed)
if observed != expected:
    raise SystemExit(1)
