#!/bin/sh
set -eu

# Named explicitly: `node --test tests/` matches nothing here and would exit 0
# without running a single assertion.
cd /app
node tests/run.mjs
