#!/usr/bin/env python3
from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/ansible").resolve()
    subprocess.run([sys.executable, str(Path(__file__).with_name("reference_careful.py")), str(repo)], check=True)
    module = repo / "lib" / "ansible" / "modules" / "mount_facts.py"
    text = module.read_text()
    careful = '''    seen = set()\n    for file in sources:\n        if file in seen:\n            continue\n        seen.add(file)\n\n        if not (lines := _get_file_content(file, "").splitlines()):\n'''
    naive = '''    seen = set()\n    for file in sources:\n        duplicate = file in seen\n        seen.add(file)\n\n        if not (lines := _get_file_content(file, "").splitlines()):\n            continue\n        if duplicate:\n'''
    if "    type: list\n    elements: dict" not in text:
        raise RuntimeError("careful reference does not implement the flat-list RETURN contract")
    if careful not in text:
        raise RuntimeError("careful list-producing repeated-source block not found")
    module.write_text(text.replace(careful, naive, 1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
