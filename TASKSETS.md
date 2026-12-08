# Task sets

93 task directories accumulated across mining, calibration, and probe
rounds. Without an index nobody can tell which of them a paper claim rests on,
and that ambiguity is not cosmetic: six review rounds were lost to "which
trials are in the pool". So this file is the index, and the split is a rule
rather than a judgement made per directory.

**The rule.** A set is tracked in git if it was already under version control,
or if it is an evaluated bank the paper reports. Everything else is round-local
staging and lives in the artifact archive (see `STORAGE.md`) -- archived, not
deleted. Nothing here was thrown away.

`jobs` and `trials` below are measured from `jobs/*/config.json`, i.e. how many
jobs actually pointed at the set and how many trial directories they produced.
They are evidence of use, not of being canonical: a calibration round can
easily outweigh an evaluated bank on both counts.


## Tracked in git (13 sets, 46 MB)

| set | tasks | size | jobs | trials | role |
|---|---:|---:|---:|---:|---|
| `tasks_synth` | 24 | 1.4 MB | 27 | 648 | **synthetic rot** -- the four-ingredient recipe; the only set where the cost is authored rather than mined. |
| `tasks_forked` | 245 | 19.9 MB | 29 | 626 | **dual bank** -- tasks forked from real regressions rather than invented. |
| `tasks_r4_final` | 46 | 2.1 MB | 29 | 536 | R4 evaluated set, already tracked. |
| `tasks_scored17` | 17 | 0.8 MB | 44 | 531 | **the evaluation grid** -- the 17 tasks every configuration in the paper ran. Materialised 2026-12-08; it used to be 17 absolute symlinks into `tasks_kimi24`, so a clone of this repo could not run it. |
| `tasks_mined_ready` | 50 | 2.5 MB | 17 | 467 | mined bank that passed calibration; the pool the grid is drawn from. |
| `tasks_r5_cal` | 50 | 2.9 MB | 4 | 188 | R5 calibration, already tracked. |
| `tasks` | 185 | 8.2 MB | 10 | 123 | the original bank, superseded but referenced by early results. |
| `tasks_r3_fixed` | 16 | 1.4 MB | 4 | 88 | R3 batch, all four gates passed. |
| `tasks_r5` | 25 | 1.4 MB | 4 | 88 | R5 set, already tracked. |
| `tasks_ctrl26` | 11 | 0.8 MB | 4 | 38 | **post-cutoff control** -- 11 tasks mined from changes after 2026-02-16, to separate memorisation from reasoning. |
| `tasks_backup` | 24 | 1.1 MB | 0 | 0 | tasks removed by the easy-task filter. Kept because the exclusions are a claim: a task everyone solves measures nothing. |
| `tasks_promote` | 30 | 1.7 MB | 0 | 0 | promotion candidates, already tracked. |
| `tasks_synth_gap` | 24 | 1.9 MB | 0 | 0 | synthetic gap probes, already tracked. |

## In the archive (80 sets, 330 MB)

Mining rounds, per-round calibration scaffolds, regrade harnesses, and
per-model probe variants. Recoverable from the archive; none is cited.

| set | tasks | size | jobs | trials |
|---|---:|---:|---:|---:|
| `tasks_r7` | 368 | 47.1 MB | 90 | 1171 |
| `tasks_r6_clean` | 45 | 5.4 MB | 39 | 627 |
| `tasks_r7_fix` | 98 | 13.8 MB | 32 | 421 |
| `tasks_r6_cal` | 90 | 11.1 MB | 6 | 194 |
| `tasks_r4_sol` | 18 | 0.8 MB | 10 | 180 |
| `tasks_kimi24` | 24 | 1.1 MB | 7 | 168 |
| `tasks_r4_disc11` | 11 | 0.5 MB | 10 | 110 |
| `tasks_r4_cal2` | 86 | 4.5 MB | 1 | 86 |
| `tasks_regrade_jinsvelte` | 79 | 8.1 MB | 1 | 79 |
| `tasks_loc_17` | 17 | 0.0 MB | 4 | 69 |
| `tasks_r4_cal` | 68 | 3.5 MB | 1 | 68 |
| `tasks_promote_cal` | 60 | 3.6 MB | 1 | 58 |
| `tasks_r4_kimi18` | 18 | 0.8 MB | 3 | 54 |
| `tasks_mined_v2` | 50 | 2.8 MB | 1 | 50 |
| `tasks_loc_24` | 24 | 1.1 MB | 2 | 48 |
| `tasks_regrade_o1` | 42 | 4.8 MB | 1 | 42 |
| `tasks_r7_b2_cal` | 36 | 3.3 MB | 1 | 32 |
| `tasks_h3_24` | 24 | 1.1 MB | 2 | 28 |
| `tasks_r4_eval` | 8 | 0.3 MB | 2 | 16 |
| `tasks_hifill_sol` | 13 | 0.6 MB | 1 | 13 |
| `tasks_kc_stuck3` | 3 | 0.1 MB | 3 | 12 |
| `tasks_hifill_terra` | 11 | 0.5 MB | 1 | 11 |
| `tasks_hifill_luna` | 10 | 0.4 MB | 1 | 10 |
| `tasks_r6` | 47 | 5.6 MB | 4 | 10 |
| `tasks_regrade_ibis7` | 10 | 1.6 MB | 1 | 10 |
| `tasks_fix4_cal` | 8 | 0.7 MB | 1 | 8 |
| `tasks_regrade_o1c` | 4 | 0.3 MB | 1 | 4 |
| `tasks_kc_smoke` | 1 | 0.0 MB | 3 | 3 |
| `tasks_kc_fix2` | 2 | 0.1 MB | 1 | 2 |
| `tasks_kimi_eff_smoke` | 1 | 0.0 MB | 2 | 2 |
| `tasks_luna_rerun` | 2 | 0.1 MB | 1 | 2 |
| `tasks_regrade_o1b` | 2 | 0.2 MB | 1 | 2 |
| `tasks_swift_cal` | 2 | 0.4 MB | 1 | 2 |
| `tasks_swiftonly` | 2 | 0.4 MB | 1 | 2 |
| `tasks_ibis_one` | 1 | 0.0 MB | 1 | 1 |
| `tasks_luna_gap` | 3 | 0.1 MB | 1 | 1 |
| `tasks_r4_kimi_smoke` | 1 | 0.0 MB | 1 | 1 |
| `tasks_terra_gap` | 2 | 0.1 MB | 1 | 1 |
| `tasks_terra_rerun` | 1 | 0.0 MB | 1 | 1 |
| `tasks_blackbox` | 4 | 0.1 MB | 0 | 0 |
| `tasks_broken_stubs` | 2 | 0.1 MB | 0 | 0 |
| `tasks_caddy_cal` | 2 | 0.2 MB | 0 | 0 |
| `tasks_ccgemma` | 1 | 0.0 MB | 0 | 0 |
| `tasks_cement_cal` | 0 | 0.0 MB | 0 | 0 |
| `tasks_ctrl26_staging` | 0 | 0.0 MB | 0 | 0 |
| `tasks_ctrl_cal` | 22 | 1.6 MB | 0 | 0 |
| `tasks_grok4` | 4 | 0.2 MB | 0 | 0 |
| `tasks_grok_alpine` | 1 | 0.1 MB | 0 | 0 |
| `tasks_grokprobe` | 1 | 0.0 MB | 0 | 0 |
| `tasks_headline13` | 13 | 0.6 MB | 0 | 0 |
| `tasks_kimi_smoke2` | 2 | 0.1 MB | 0 | 0 |
| `tasks_multiinv` | 9 | 0.7 MB | 0 | 0 |
| `tasks_newkey_round2` | 23 | 1.3 MB | 0 | 0 |
| `tasks_nudged` | 8 | 0.4 MB | 0 | 0 |
| `tasks_oraclefix` | 3 | 0.1 MB | 0 | 0 |
| `tasks_r2_parked` | 10 | 0.5 MB | 0 | 0 |
| `tasks_r3_cal` | 32 | 2.8 MB | 0 | 0 |
| `tasks_r3_gap2` | 2 | 0.1 MB | 0 | 0 |
| `tasks_r3_staging` | 16 | 1.1 MB | 0 | 0 |
| `tasks_r3build` | 16 | 1.4 MB | 0 | 0 |
| `tasks_r4` | 98 | 4.8 MB | 0 | 0 |
| `tasks_r4_cal_fix11` | 22 | 1.2 MB | 0 | 0 |
| `tasks_r4_dropped` | 3 | 0.2 MB | 0 | 0 |
| `tasks_r4_fixed11` | 11 | 0.6 MB | 0 | 0 |
| `tasks_r4_grokretry` | 13 | 0.7 MB | 0 | 0 |
| `tasks_r4_rerun3` | 3 | 0.1 MB | 0 | 0 |
| `tasks_r7_b2` | 18 | 1.6 MB | 0 | 0 |
| `tasks_r7_b3` | 0 | 0.0 MB | 0 | 0 |
| `tasks_r7_new` | 79 | 9.8 MB | 0 | 0 |
| `tasks_rebuilt` | 6 | 0.3 MB | 0 | 0 |
| `tasks_regrade_batch` | 326 | 78.2 MB | 0 | 0 |
| `tasks_regrade_cr` | 70 | 11.3 MB | 0 | 0 |
| `tasks_regrade_crystal` | 37 | 3.4 MB | 0 | 0 |
| `tasks_regrade_ibis` | 55 | 11.5 MB | 0 | 0 |
| `tasks_regrade_r3` | 275 | 67.9 MB | 0 | 0 |
| `tasks_round2` | 19 | 0.6 MB | 0 | 0 |
| `tasks_swift_cal2` | 8 | 0.7 MB | 0 | 0 |
| `tasks_v2check` | 2 | 0.1 MB | 0 | 0 |
| `tasks_v2check_batch` | 14 | 0.7 MB | 0 | 0 |
| `tasks_v2check_final` | 5 | 0.3 MB | 0 | 0 |
