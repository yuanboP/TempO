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
