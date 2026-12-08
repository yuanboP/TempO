#!/bin/sh
set -eu

# The repository is authored, not cloned: nothing here reaches the network, which
# is also what makes the task impossible to have memorised.
cd /app
python -m compileall -q . >/dev/null
python -m unittest discover -s tests -q
