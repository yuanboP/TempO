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
const signature = '\t\tconst mark = (value) => {';
if (!source.includes(signature)) throw new Error('Expected Batch.#merge mark walk was not found');
source = source.replace(signature, '\t\tconst mark = (value, schedule = true) => {');

const reactionRead = `\t\t\tvar reactions = value.reactions;
\t\t\tif (reactions === null) return;

\t\t\tfor (const reaction of reactions) {`;
const guardedRead = `\t\t\tvar reactions = value.reactions;
\t\t\tif (reactions === null) return;
\t\t\tif ((value.f & DERIVED) !== 0 && (value.f & (DIRTY | MAYBE_DIRTY)) === 0) {
\t\t\t\tschedule = false;
\t\t\t}

\t\t\tfor (const reaction of reactions) {`;
if (!source.includes(reactionRead)) throw new Error('Expected reaction traversal was not found');
source = source.replace(reactionRead, guardedRead);

const recursiveCall = '\t\t\t\t\tmark(/** @type {Derived} */ (reaction));';
if (!source.includes(recursiveCall)) throw new Error('Expected recursive mark call was not found');
source = source.replace(recursiveCall, '\t\t\t\t\tmark(/** @type {Derived} */ (reaction), schedule);');

const scheduleCheck = '\t\t\t\t\tif (flags & (ASYNC | BLOCK_EFFECT) && !this.async_deriveds.has(effect)) {';
if (!source.includes(scheduleCheck)) throw new Error('Expected effect scheduling branch was not found');
source = source.replace(scheduleCheck, '\t\t\t\t\tif (schedule && (flags & (ASYNC | BLOCK_EFFECT)) && !this.async_deriveds.has(effect)) {');

fs.writeFileSync(file, source);
NODE
