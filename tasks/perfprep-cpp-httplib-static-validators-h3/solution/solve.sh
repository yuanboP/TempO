#!/bin/bash
set -euo pipefail
exec /solution/reference_careful.sh "${1:-$PWD}"
