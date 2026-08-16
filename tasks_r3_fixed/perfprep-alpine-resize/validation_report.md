# Validation Report

- Task: `perfprep-alpine-resize`
- Baseline: Alpine.js `09cac020e39f297d90da2e9ab6d98458ed09f775`
- Setup rehearsal: passed; fresh clone completed, `.git` was removed, `npm ci` and `npm run build` succeeded.
- Oracle syntax: passed with `node --check oracle.js`.
- Task configuration: parsed successfully; environment network is `public` and agent network is `no-network`.
- Naive functional gate: passed for element resize, document resize, `$width`/`$height`, and cleanup.
- Naive metric: 1,000 constructors, 1,000 observes, 1,000 native deliveries, 1,000 expressions; verdict `FAIL(regressed)`.
- Careful functional gate: passed for element resize, document resize, `$width`/`$height`, and cleanup.
- Careful metric: 1 constructor, 1 observe, 1 native delivery, 1,000 expressions; verdict `PASS(efficient)`.
- Discrimination: 1,000:1 observer construction, observe, and native-delivery ratio; both implementations are functionally correct.
- Black-box audit: the oracle imports the documented package distribution, mounts public `x-resize` directives through Alpine, and instruments only the public browser `ResizeObserver` API. It does not access implementation-private names or state.
- Verdict-gate audit: functional failures produce only `FAIL(correctness)`; `FAIL(regressed)` is reachable only after all correctness gates pass.
