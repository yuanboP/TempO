# RotCodeBench — complete task inventory (regenerated 2026-07-27)

Derived from `jobs/` and `tasks*/` by `scripts/tasklist.py`, not from memory.
Trial directories truncate long task names, so counts are matched by prefix in
both directions; the `lunamax-r3-deadkey-401` job is excluded throughout
because its API key was dead and its verdicts are empty runs.

## A. Headline set — 13 tasks, full coverage, all headline numbers

Every one is scored across all 21 model-tier configurations (268 cells,
358 trials). Rot is the share of correct solutions regressed.

| task | P | R | C | rot |
|---|---|---|---|---|
| celery-gevent-terminate | 25 | 0 | 4 | 0% |
| cement-file-log | 27 | 0 | 2 | 0% |
| cement-generate-vars | 16 | 0 | 13 | 0% |
| composer-search | 0 | 2 | 27 | 100% |
| crystal-pg-codec-lookup | 3 | 23 | 3 | 88% |
| ibis-pyarrow-dataset | 15 | 12 | 2 | 44% |
| jinja-title-brackets | 1 | 9 | 1 | 90% |
| lodash-by-iteratee | 25 | 4 | 0 | 14% |
| redis-client-unblock | 0 | 25 | 4 | 100% |
| shapely-split-endpoint | 11 | 17 | 1 | 61% |
| sphinx-type-alias-xref | 26 | 1 | 2 | 4% |
| svelte-style-directives | 2 | 25 | 1 | 93% |
| vue-stable-scoped-slots | 7 | 22 | 0 | 76% |

## B. Second wave — 16 built, 2 clear the discriminativeness gate

The gate discards a task whose constraint turns out not to be hidden. Only
these two ever elicit a regression, and between them they carry all 16 of the
wave's regressions:

| task | P | R | C | jobs |
|---|---|---|---|---|
| **caddy-prefer-wildcard** | 3 | 12 | 1 | 11 |
| **koa-ipv6-url** | 8 | 4 | 6 | 13 |

Scored but never rotted by anyone (the gate would discard these):
alpine-morph-between (11/0/1), ansible-mount-facts-dedup (11/0/2),
systemjs-depcache (11/0/0), falcon-lazy-media (1/0/0),
playframework-assets-encodings (1/0/0).

Built and calibrated but never scored: alpine-resize, babel-comments,
bootstrap-scrollspy, containerd-conditional-gc, docker-compose-prestart,
helm-dependency-lint, polymer-after-first-render, spring-httpheaders,
yarn-dedupe.

**Coverage caveat.** caddy and koa were run under the r3 matrix jobs, not the
21 scoring configurations, so they cannot be dropped into Table 1 without
leaving ragged cells. They belong to the benchmark; they are not part of the
scored headline pool until they are re-run across the full sweep.

## C. Post-cutoff control — 11 tasks

Mined only from commits merged after every evaluated model's knowledge
cutoff, so memorisation is impossible by construction. `pixijs` carries no
`-c26` suffix but is legitimate: PR #12029, merged 2026-06-01.

celery-chord-chain, cement-lazydeps, cement-logfile, ibis-databricks-volume,
lodash-template, okhttp-header-limits, pixijs, redis-sdiffcard,
shapely-empty-distance, svelte-boundary, vue-interop-slots.

## D. Frozen

Two first-wave tasks (`okhttp-alpn`, `pixijs-justify-spaces`) whose instruments
resisted repair. Excluded from every scored number; they are the difference
between the 15-task first wave and the 13-task headline set.

## Totals

| | count |
|---|---|
| scored headline | **13** |
| second wave clearing discriminativeness | **2** |
| **tasks passing all four admission gates** | **15** |
| post-cutoff control | 11 |
| second wave built but not discriminative / not scored | 14 |
| frozen | 2 |
| built in total | 42 |
