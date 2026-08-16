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
'''
new = '''            elif (self.tasks and isinstance(self.tasks[-1], chord)
                  and isinstance(other, chord)):
                # Keep explicit chords ordered by folding the next chord into
                # the preceding chord body.
                sig = self.clone()
                sig.tasks[-1].body = sig.tasks[-1].body | other
                return sig
            elif self.tasks and isinstance(self.tasks[-1], chord):
                # CHAIN [last item is chord] -> chain with chord body.
                sig = self.clone()
                sig.tasks[-1].body = sig.tasks[-1].body | other
                return sig
'''
if old not in text:
    raise SystemExit("expected canvas composition block not found")
path.write_text(text.replace(old, new, 1))
PY
