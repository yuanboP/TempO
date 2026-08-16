#!/usr/bin/env bash
set -euo pipefail

if [[ -f packages/svelte/src/internal/client/reactivity/batch.js ]]; then
	REPO="$PWD"
else
	REPO="${REPO_DIR:-/app/svelte}"
fi

cd "$REPO"
node <<'NODE'
const fs = require('node:fs');
const file = 'packages/svelte/src/internal/client/reactivity/batch.js';
let source = fs.readFileSync(file, 'utf8');
const before = `\t\tconst mark = (value) => {
\t\t\tvar reactions = value.reactions;
\t\t\tif (reactions === null) return;

\t\t\tfor (const reaction of reactions) {`;
const after = `\t\tconst mark = (value) => {
\t\t\tvar reactions = value.reactions;
\t\t\tif (reactions === null) return;
\t\t\t// skip if value is derived and is neither dirty nor maybe dirty. transitive
\t\t\t// deriveds (a derived depending on another derived) are only MAYBE_DIRTY, so
\t\t\t// we must continue traversing them to reach the effects that depend on them
\t\t\tif ((value.f & DERIVED) !== 0 && (value.f & (DIRTY | MAYBE_DIRTY)) === 0) {
\t\t\t\treturn;
\t\t\t}

\t\t\tfor (const reaction of reactions) {`;

if (source.includes(after)) process.exit(0);
if (!source.includes(before)) throw new Error('Expected Batch.#merge mark walk was not found');
fs.writeFileSync(file, source.replace(before, after));
NODE
