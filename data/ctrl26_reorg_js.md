# ctrl26 JS/JVM task reorg -> Harbor 2.0 layout (2026-07-24)

Converted 5 flat packages in `tasks_ctrl26/` to the canonical exemplar layout
(`tasks/perfprep-lodash-by-iteratee` node exemplar, `tasks/perfprep-okhttp-alpn`
jvm exemplar; conventions cross-checked against already-converted sibling
`perfprep-celery-chord-chain-c26`).

## Per-task layout (all 5)
- `environment/Dockerfile` + `environment/setup.sh` (moved from top-level `setup.sh`, unmodified)
- `tests/test.sh` (new evidence-mode wrapper) + oracle moved into `tests/` byte-identical (`mv`, zero edits)
- `solution/solve.sh` (new) + copy of `reference_careful.*` (solution dir self-contained, exemplar okhttp pattern)
- `reference_naive.*` / `reference_careful.*` kept at top (exemplar convention); `package.json` validation-metadata kept at top
- `task.toml` rewritten to exemplar schema 1.3: `name = "nodus/<dirname>"`, exemplar artifacts exclude list,
  `[agent] timeout_sec=1800 network_mode="allowlist"` with the exemplar's exact 7 allowed_hosts,
  `[verifier] 600 no-network`, `[environment] public, build_timeout_sec=900, os=linux`.
  All tomllib-parse clean; all shell scripts `bash -n` clean; JS oracles `node --check` clean; exec bits set.

## test.sh contract (identical across tasks, per okhttp-alpn exemplar)
default `0.0` -> run oracle under `timeout 540` capturing output -> print output ->
grep `PASS(efficient)` sets `1.0` in `/logs/verifier/reward.txt` -> stderr `reward=X exit=N` -> `exit 0`.
(Oracles also self-write reward.txt; wrapper re-asserts the final value — consistent either way.)

## Per-task specifics
| task | image | workdir | resources | oracle invocation |
|---|---|---|---|---|
| perfprep-lodash-template-c26 | node:22-bookworm | /workspace/lodash | 2 cpu / 4096 MB / 10 GB | `node tests/oracle.js /workspace/lodash` |
| perfprep-okhttp-header-limits-c26 | debian:12-slim (+git curl python3 tar) | /app | 2 cpu / 4096 MB / 12 GB | `bash tests/oracle.sh` (gradle --offline) |
| perfprep-pixijs | node:22-bookworm | /workspace/pixijs | 2 cpu / 4096 MB / 16 GB | `node tests/oracle.mjs` (self-rebuilds lib) |
| perfprep-svelte-boundary-c26 | node:22-bookworm | /app/svelte | 2 cpu / 4096 MB / 20 GB | `bash tests/oracle.sh` (corepack pnpm vitest) |
| perfprep-vue-interop-slots-c26 | node:22-bookworm | /workspace/vue-core | 2 cpu / 4096 MB / 12 GB | `bash tests/oracle.sh` (corepack pnpm vitest) |

okhttp extras: setup.sh bundles JDK 21 into /app/.jdk (gradlew patched to use it) and warms
`GRADLE_USER_HOME=/app/.gradle-user-home`; Dockerfile exports `JAVA_HOME`/`GRADLE_USER_HOME`/`PATH`
via ENV so agent + offline verifier shells inherit them; artifacts exclude list extended with
`.jdk`, `.gradle-user-home`, `build` (build caches, not agent work). Inner oracle timeout 540s
(vs exemplar 480s) to give gradle/vitest headroom while staying under the 600s verifier cap.

## Risks / notes (not blockers, flagged for validation runs)
1. build_timeout_sec=900 per spec is tighter than the flat tomls for pixijs (was 1200: npm ci +
   build:lib), okhttp (was 1200: gradle cold download + HeadersTest warm-up), svelte/vue (were 1800:
   pnpm install + build). If image builds time out, raise build_timeout_sec first.
2. memory 4096 MB is below flat pixijs/svelte/vue values (8192); oracle-side rebuilds (pixijs
   build:lib, vitest workers) are the main pressure point.
3. svelte agent timeout reduced 3600 -> 1800 per spec.
4. corepack pnpm works offline in the verifier because the exact pnpm version is cached under
   /root/.cache during image build (same assumption as the flat packages, which were also
   no-network verifiers).
5. Oracle semantics untouched: files moved with `mv`; solution copies of reference_careful are
   byte-identical `cp`. solve.sh only sets REPO_DIR/cwd plumbing.
