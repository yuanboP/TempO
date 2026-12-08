#!/usr/bin/env python3
from __future__ import annotations

import base64
import subprocess
import sys
import zlib
from pathlib import Path

PATCH = (
    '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'
)


def main() -> int:
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/ansible").resolve()
    subprocess.run(
        ["patch", "-s", "-p1"],
        cwd=repo,
        input=zlib.decompress(base64.b64decode(PATCH)),
        check=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
