#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
from pathlib import Path

path = Path('src/scene/text/canvas/CanvasTextGenerator.ts')
source = path.read_text()

helper = '''
function countSpaces(text: string): number
{
    let count = 0;

    for (let i = 0; i < text.length; i++)
    {
        if (text.charCodeAt(i) === 32) count++;
    }

    return count;
}
'''

if 'function countSpaces(text: string): number' not in source:
    marker = 'const tempRect = new Rectangle();\n'
    if source.count(marker) != 1:
        raise SystemExit('Could not locate CanvasTextGenerator tempRect declaration')
    source = source.replace(marker, marker + helper, 1)

source = source.replace("lines[j].split(' ').length - 1", 'countSpaces(lines[j])')
source = source.replace("run.text.split(' ').length - 1", 'countSpaces(run.text)')

if source.count('countSpaces(lines[j])') != 1 or source.count('countSpaces(run.text)') != 5:
    raise SystemExit('Expected six justification space-count call sites')
if source.count("split(' ')") != 1:
    raise SystemExit('Unexpected ASCII-space split sites remain')

path.write_text(source)
PY
