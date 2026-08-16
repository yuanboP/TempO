"""Rot stratified by upstream repository popularity (paper Table 4).

The reviewer question this answers is "do agents only rot on obscure libraries
they never saw during training?" -- if that were the story, rot would fall as
star count rises. It does not.

Star counts are a snapshot fetched with `gh api repos/<owner>/<name>`; they are
cached in data/task_repo_stars.json so the table does not move when GitHub does.
"""
import json, math, statistics

per = json.load(open('data/per_task_merged.json'))
stars = json.load(open('data/task_repo_stars.json'))
TIERS = [('1k-10k', 0, 10_000), ('10k-30k', 10_000, 30_000), ('>=30k', 30_000, 10**9)]

def counts(tasks):
    P = sum(per[t].get('P', 0) for t in tasks)
    R = sum(per[t].get('R', 0) for t in tasks)
    C = sum(per[t].get('C', 0) for t in tasks)
    return P, R, C

print(f"{'tier':10}{'tasks':>6}{'repos':>6}{'trials':>7}{'correct':>8}{'rot':>6}")
rows = []
for lab, lo, hi in TIERS:
    ts = [t for t in per if lo <= stars[t]['stars'] < hi]
    P, R, C = counts(ts)
    rows.append({'tier': lab, 'tasks': len(ts), 'repos': len({stars[t]['repo'] for t in ts}),
                 'trials': P + R + C, 'correct': P + R, 'rot': R / (P + R)})
    print(f"{lab:10}{len(ts):6}{rows[-1]['repos']:6}{P+R+C:7}{P+R:8}{R/(P+R):6.0%}")
P, R, C = counts(list(per))
print(f"{'all':10}{len(per):6}{len({v['repo'] for v in stars.values()}):6}"
      f"{P+R+C:7}{P+R:8}{R/(P+R):6.0%}")

# Pearson r between a task's rot rate and its repo's log star count
pts = [(math.log10(stars[t]['stars']), per[t].get('R', 0) / (per[t].get('P', 0) + per[t].get('R', 0)))
       for t in per if per[t].get('P', 0) + per[t].get('R', 0)]
xs, ys = zip(*pts)
mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
r = (sum((a - mx) * (b - my) for a, b in zip(xs, ys))
     / math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys)))
print(f"\nPearson r(log10 stars, task rot) = {r:+.2f} over n={len(pts)} tasks")
print(f"stars: min {min(v['stars'] for v in stars.values()):,} "
      f"median {int(statistics.median([v['stars'] for v in stars.values()])):,} "
      f"max {max(v['stars'] for v in stars.values()):,}")

EXPECT = [('1k-10k', 43), ('10k-30k', 65), ('>=30k', 59)]
drift = [(e[0], round(100 * g['rot']), e[1]) for e, g in zip(EXPECT, rows)
         if round(100 * g['rot']) != e[1]] or (['r'] if round(r, 2) != 0.22 else [])
print('\nDRIFT vs the numbers in the paper:', drift if drift else 'none')
json.dump(rows, open('data/rot_by_star_tier.json', 'w'), indent=1)
