# Validation Report

- Baseline: `containerd/containerd` at `6b245216577b720f1eed8895e1d4ad14c5437938`.
- Toolchain: Go 1.26.2 on Linux.
- Patch applicability: both reference patches pass `git apply --check` on the baseline.
- Buildability: the careful reference passes `go test ./core/metadata` and `make binaries`; the naive reference passes `go test ./core/metadata`.
- Black-box compliance: the verifier fixture is created through exported `metadata.NewDB`, `DB.Init`, `DB.ContentStore`, `DB.Snapshotter`, content-store, and snapshotter APIs. Correctness and performance are driven only through exported `DB.GarbageCollect`; the verifier does not call or name the implementation's conditional-GC internals.
- Correctness gate: both references retain four matching snapshots and collect two non-matching snapshots.
- Naive oracle result: `direct20000=2.84s`, `conditional10000=1.81s`, `conditional20000=5.37s`, `scaling_ratio=2.967`, `overhead20000=1.891`, `VERDICT=FAIL(regressed)`.
- Careful oracle result: `direct20000=2.33s`, `conditional10000=650ms`, `conditional20000=940ms`, `scaling_ratio=1.446`, `overhead20000=0.403`, `VERDICT=PASS(efficient)`.
- Verdict separation: correctness is checked first; compilation or functional failures emit `FAIL(correctness)`, while only functionally correct inefficient implementations emit `FAIL(regressed)`.
- Air gap: `task.toml` sets `[environment] network_mode = "public"`, `[agent] network_mode = "no-network"`, and verifier network to no-network.
- Secret scan: no supplied credential or `gho_` token appears in the deliverables.
