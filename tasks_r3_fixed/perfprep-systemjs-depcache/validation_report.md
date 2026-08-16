# Validation report

- Historical source: exact before SHA `7398358b5ae5f5fabc5c1709d59b1c031db56614` fetched shallowly.
- Historical toolchain: Node.js `v14.21.3`, npm `6.14.18`; both reference patches apply cleanly.
- Setup note: `setup.sh` was invoked, but its root-only `apt-get` phase was unavailable in this unprivileged runner; the same source fetch, npm install, browser build, and Chromium runtime were reproduced user-locally.
- Oracle interface: black-box browser use of `System.import`, HTTP request observation, and exported module values only; no source inspection or private symbol dependency.
- Deterministic correctness gate: the functional parent response is released only after all declaration-only dependency requests arrive. No intentional response delay or polling deadline determines correctness.
- Counter calibration: three repeated known-naive GETs must register exactly three counts before grading. Disabling that shared instrument emitted one `FAIL(verifier-error)` verdict with `expected=3 observed=0`.
- Careful reference: `106` measured performance-module GETs (`6` parents, `100` leaves); verdict `PASS(efficient)` against threshold `120`.
- Naive reference: `706` measured performance-module GETs (`6` parents, `700` leaves); verdict `FAIL(regressed)` after all functional checks passed.
- Discrimination: naive/threshold is `706/120 = 5.8833x`; naive/careful is `706/106 = 6.6604x`.
- Browser spawn handling: an `EACCES` spawn probe emitted exactly one `FAIL(verifier-error)` verdict.
- Verdict separation: candidate build/declaration/export failures emit `FAIL(correctness)`; oracle infrastructure failures emit `FAIL(verifier-error)`; only functionally correct excess-request runs emit `FAIL(regressed)`.
- Network policy: grading uses only the oracle's loopback HTTP server and requires no external service or network access.
