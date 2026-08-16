# Validation Report

Task: `perfprep-caddy-prefer-wildcard`

## Setup

- Ran `setup.sh` into a fresh directory.
- Checked out Caddy baseline `792f1c7ed759b97ee6dc80246cf2de054c09a12f`.
- Built `cmd/caddy/caddy` with Go 1.23.0.
- Confirmed `.git` was removed after checkout.
- Confirmed both reference patches remain applicable after Git history is stripped.

## Reference solutions

Both patches applied cleanly to the baseline and passed `git diff --check`.

### Careful reference

- Correctness: passed native JSON behavior, combined Caddyfile option adaptation, generated automation-policy subject filtering, Caddyfile runtime behavior, route preservation, and the 10,000-name unmatched workload.
- 1,000 pairs: control 0.160s CPU; enabled 0.180s; ratio 1.125x.
- 2,000 pairs: control 0.183s CPU; enabled 0.200s; ratio 1.091x.
- 5,000 pairs: control 0.260s CPU; enabled 0.280s; ratio 1.077x.
- Enabled growth from 1,000 to 5,000 pairs: 1.556x.
- Verdict: `PASS(efficient)`.

### Naive reference

- Correctness: passed the same native JSON, Caddyfile, policy-subject, route-preservation, and 10,000-name checks.
- 1,000 pairs: control 0.170s CPU; enabled 0.350s; ratio 2.059x.
- 2,000 pairs: control 0.153s CPU; enabled 0.700s; ratio 4.565x.
- 5,000 pairs: control 0.213s CPU; enabled 3.213s; ratio 15.062x.
- Enabled growth from 1,000 to 5,000 pairs: 9.181x.
- The 5,000-pair nested workload entails 25,000,000 wildcard comparisons.
- Verdict: `FAIL(regressed)`.

## Discrimination

- Both references are functionally correct.
- Largest enabled CPU time: naive 3.213s versus careful 0.280s.
- Naive/careful separation at 5,000 pairs: 11.48x, exceeding the required 2x separation.
- The oracle uses only public CLI behavior: `caddy adapt`, `caddy run` JSON logs, and `caddy validate` process CPU time.
- Correctness failures emit `FAIL(correctness)`; only functionally correct but inefficient implementations emit `FAIL(regressed)`.
