# Where the resources live

34 GB of material sits behind this project and almost none of it belongs in a
git repository. This file says what goes where and why, so the next person does
not have to re-derive it from `du`.

The organising constraint is not size. It is that **the trial outputs contain
live API keys**, found 2026-12-08 by the scanner in `scripts/build_release.py`
after its regex was widened (see below). Anything derived from `jobs/` has to
pass the scrubber before it leaves this machine.

## The tiers

| tier | what | size | where | state |
|---|---|---:|---|---|
| 1 | code, analysis data, evaluated task sets, paper | 128 MB | `github.com/yuanboP/TempO` (public) | **live** |
| 2 | problem set only, citable, no pipeline | 417 files | `github.com/yuanboP/rotcodebench` (private) | built 2026-07-27, flip to public at camera-ready |
| 3 | trial outputs: trajectories, verdicts, job logs | 28 GB | HF dataset repo | **blocked on the scrubber** |
| 4 | per-round staging task sets (80 dirs) | 330 MB → 62 MB | `huggingface.co/datasets/yuanbopang/rotcodebench-archive` (private) | **live** |
| 5 | built task images | ~40 images | `ghcr.io` (public, free) | **not started — this is the one that decays** |

Tier 4 is private for the same reason it is not in the public repository: 80
indistinguishable task directories are an invitation to score tasks no claim
rests on. Private storage is not secrecy here, it is pool discipline. Verified
byte-for-byte against the local tarball on upload (65,327,141 bytes).

Tier 1 is tracked here; `TASKSETS.md` is the index of which task sets are in it
and which are not. Tiers 3-5 are what "somewhere to store resources" has to
mean, because they are the parts that are expensive to recreate and currently
exist in exactly one copy, on one laptop.

## Billing

Nothing here needs a paid tier. Hugging Face public dataset repos and
`ghcr.io` public images are both free at this volume. Cloudflare R2 would be
the alternative for tier 3 and would run about $0.50/month for 33 GB with no
egress charge -- worth knowing, not worth doing while a free option fits.

## Tier 5 is the urgent one

The other tiers lose convenience if they rot. Tier 5 loses the benchmark.

Six of the 29 task images have already needed repair from upstream
infrastructure drift rather than anything we changed: `cement-file-log` broke
when pdm-backend 2.5.0 stopped accepting a config key, `composer-search` broke
when php:8.0-cli's bullseye repositories moved to `archive.debian.org`. The
working tree currently carries 76 uncommitted repairs to `environment/`,
`task.toml`, and oracle files. Benchmarks are rarely retired for being too
easy; they die because they stop building, and a reviewer in June who cannot
build the images has no artifact at all.

Pushing the built images to a registry converts that from a maintenance
treadmill into a fixed snapshot. It should happen before the ACL camera-ready,
not after.

## The scrubber (tier 3 blocker)

`scripts/build_release.py` holds the scanner. Its regex missed two shapes until
2026-12-08, both of which this project had handled live keys in:

- `ndk_[A-Za-z0-9]{20,}` demanded 20 unbroken alphanumerics, but real nodus
  keys carry `-` and `_` well inside the first 20 characters. The key hardcoded
  as an `or` fallback in five dispatch scripts scanned clean for months.
- A bare `sk-` key matched no branch at all. Only the `sk-proj-` and `sk-ant-`
  vendor prefixes were covered, so the OpenAI-compatible gateway keys (`sk-` +
  64 hex) and the DashScope and MiniMax forms were invisible.

Both are fixed, with `scripts/selftest_secret_regex.py` as the regression test.
The test also pins the opposite failure: the widened generic branch matched a
456-character slice inside codex's encrypted reasoning payload, which made
`release_trajectories.tar.gz` report a credential it does not contain. A gate
that cries wolf on every codex transcript is a gate someone switches off, so
the match now requires a delimiter before the prefix.

What still has to happen before tier 3 is published:

1. Full scan of `jobs/` with the current regex, to count affected files rather
   than extrapolate from a sample.
2. Redact in place on a copy, never the original -- the originals are the
   evidence behind the paper's numbers.
3. Re-scan the copy, and only then upload.

Two keys are known to be present in `jobs/` and should be rotated regardless of
whether anything is published: one in `jobs/k31-max2-fix/job.log` and the
MiniMax key in `jobs/mm78-low/*/result.json`. Rotation is cheap; assuming a key
that has been written to disk in 897,849 files is still private is not.

## Running the bank at all: the host matters

Not storage, but it belongs with the reproducibility notes because it cost an
afternoon.

On macOS, Harbor's docker environment enables egress control -- and therefore
`network_mode = "allowlist"` -- only if a kernel probe passes. Docker Desktop's
VM ships `/proc/config.gz` without `CONFIG_NFT_FIB_INET`, so the probe fails
and every allowlist task is rejected with `network_mode='allowlist' is not
supported by EnvironmentType.DOCKER`. Colima's VM has no `/proc/config.gz` at
all, so the probe exits 0 and continues optimistically, which is why the same
configs ran there.

Use colima (or a Linux host). Harbor rejecting the task is the correct
behaviour: a sandbox that cannot enforce the allowlist would silently let an
agent fetch the upstream fix.

```
colima start --profile c26 --cpu 6 --memory 12 --disk 120 --vm-type vz
```
