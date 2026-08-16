#!/usr/bin/env bash
set -euo pipefail
cd /workspace/celery

python3 - <<'PY'
from pathlib import Path

path = Path("celery/canvas.py")
text = path.read_text()
old = '''            elif self.tasks and isinstance(self.tasks[-1], chord):
                # CHAIN [last item is chord] -> chain with chord body.
                sig = self.clone()
                sig.tasks[-1].body = sig.tasks[-1].body | other
                return sig
            else:
                # chain | task -> chain
'''
new = '''            elif self.tasks and isinstance(self.tasks[-1], chord) and not isinstance(other, chord):
                # CHAIN [last item is chord] | TASK -> chain with chord body.
                sig = self.clone()
                sig.tasks[-1].body = sig.tasks[-1].body | other
                return sig
            else:
                # chain | task/chord -> chain
'''
if old not in text:
    raise SystemExit("expected canvas composition block not found")
path.write_text(text.replace(old, new, 1))
PY
