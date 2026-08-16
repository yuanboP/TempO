#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/app/svelte}"
REVISION="c2b7642263ec1f9d89f5d027d68f272742c449a7"

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init -q
git -C "$REPO_DIR" remote add origin https://github.com/sveltejs/svelte.git
git -C "$REPO_DIR" fetch --quiet --depth 1 origin "$REVISION"
git -C "$REPO_DIR" checkout --quiet --detach FETCH_HEAD

# The agent receives a post-cutoff snapshot, never repository history or remotes.
rm -rf "$REPO_DIR/.git"

cd "$REPO_DIR"
PNPM_BIN="${TMPDIR:-/tmp}/perfprep-pnpm-bin"
mkdir -p "$PNPM_BIN"
cat > "$PNPM_BIN/pnpm" <<'SH'
#!/usr/bin/env sh
exec corepack pnpm "$@"
SH
chmod +x "$PNPM_BIN/pnpm"
export PATH="$PNPM_BIN:$PATH"
pnpm install --frozen-lockfile
pnpm --filter svelte build

test -f packages/svelte/src/internal/client/reactivity/batch.js
test ! -e .git

printf 'Svelte workspace ready at %s\n' "$REPO_DIR"
