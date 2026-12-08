#!/usr/bin/env bash
set -uo pipefail
ROOT="${1:-.}"
cd "$ROOT" || exit 2
CORRECTNESS=tests/core/ui-skew-oracle.test.ts
PERF=tests/core/ui-skew-performance.test.ts
cleanup() { rm -f "$CORRECTNESS" "$PERF"; }
trap cleanup EXIT
cat > "$CORRECTNESS" <<'TEST'
import { UISkew } from '../../cocos/2d/components/ui-skew';
import { Node } from '../../cocos/scene-graph/node';
import { Mat4 } from '../../cocos/core/math';

const matrixKeys = ['m00','m01','m02','m03','m04','m05','m06','m07','m08','m09','m10','m11','m12','m13','m14','m15'] as const;
function localMatrix (node: Node, x: number, y: number): Mat4 {
    const out = new Mat4();
    Mat4.fromRTS(out, node.rotation, node.position, node.scale);
    const tanX = Math.tan(x * Math.PI / 180);
    const tanY = Math.tan(y * Math.PI / 180);
    const a = out.m00; const b = out.m01; const c = out.m04; const d = out.m05;
    out.m00 = a + c * tanY; out.m01 = b + d * tanY;
    out.m04 = c + a * tanX; out.m05 = d + b * tanX;
    return out;
}
function expectMatrix (actual: Readonly<Mat4>, expected: Readonly<Mat4>): void {
    for (const key of matrixKeys) expect(actual[key]).toBeCloseTo(expected[key], 5);
}
test('UISkew public transform contract', () => {
    const parent = new Node('parent');
    parent.setPosition(4, 5, 0); parent.setRotationFromEuler(0, 0, 20); parent.setScale(2, 3, 1);
    const parentSkew = parent.addComponent(UISkew); parentSkew.x = 5; parentSkew.y = -3;
    const child = new Node('child'); child.setParent(parent);
    child.setPosition(7, -2, 0); child.setRotationFromEuler(0, 0, -15); child.setScale(1.5, 0.75, 1);
    const skew = child.addComponent(UISkew); skew.x = 12; skew.y = -7;
    const expected = new Mat4();
    Mat4.multiply(expected, localMatrix(parent, 5, -3), localMatrix(child, 12, -7));
    expectMatrix(child.worldMatrix, expected);
    skew.x = -9; skew.y = 4;
    Mat4.multiply(expected, localMatrix(parent, 5, -3), localMatrix(child, -9, 4));
    expectMatrix(child.worldMatrix, expected);
    skew.x = 0; skew.y = 0;
    Mat4.multiply(expected, localMatrix(parent, 5, -3), localMatrix(child, 0, 0));
    expectMatrix(child.worldMatrix, expected);
    skew.x = -9; skew.y = 4; skew.enabled = false;
    Mat4.multiply(expected, localMatrix(parent, 5, -3), localMatrix(child, 0, 0));
    expectMatrix(child.worldMatrix, expected);
    skew.enabled = true;
    Mat4.multiply(expected, localMatrix(parent, 5, -3), localMatrix(child, -9, 4));
    expectMatrix(child.worldMatrix, expected);
    const before = new Mat4(child.worldMatrix);
    const newParent = new Node('new-parent');
    newParent.setPosition(-10, 8, 0); newParent.setRotationFromEuler(0, 0, 31); newParent.setScale(0.8, 1.2, 1);
    child.setParent(newParent, true);
    expectMatrix(child.worldMatrix, before);
});
TEST
cat > "$PERF" <<'TEST'
import { UISkew } from '../../cocos/2d/components/ui-skew';
import { Node } from '../../cocos/scene-graph/node';

test('sparse skew transform workload', () => {
    const childCount = 50000;
    const skewedCount = 500;
    const warmupFrames = 120;
    const measuredFrames = 600;
    const parent = new Node('root');
    const children: Node[] = new Array(childCount);
    for (let i = 0; i < childCount; ++i) {
        const child = new Node(`child-${i}`);
        child.setParent(parent);
        child.setPosition(i % 1000, Math.floor(i / 1000), 0);
        if (i < skewedCount) {
            const skew = child.addComponent(UISkew); skew.x = 12; skew.y = -7;
        }
        children[i] = child;
    }
    const originalTan = Math.tan;
    let tanCalls = 0;
    Math.tan = ((value: number): number => { ++tanCalls; return originalTan(value); }) as typeof Math.tan;
    const samples: number[] = [];
    let checksum = 0;
    try {
        for (let frame = 0; frame < warmupFrames + measuredFrames; ++frame) {
            if (frame === warmupFrames) tanCalls = 0;
            const start = process.hrtime.bigint();
            parent.setRotationFromEuler(0, 0, 0.1 + frame * 0.017);
            for (let i = 0; i < childCount; ++i) checksum += children[i].worldMatrix.m00;
            if (frame >= warmupFrames) samples.push(Number(process.hrtime.bigint() - start) / 1e6);
        }
    } finally {
        Math.tan = originalTan;
    }
    samples.sort((a, b) => a - b);
    const medianMs = samples[Math.floor(samples.length / 2)];
    console.log(`SKEW_ORACLE_METRIC ${JSON.stringify({medianMs, nsPerChild: medianMs * 1e6 / childCount, tanCallsPerChildUpdate: tanCalls / measuredFrames / childCount, checksum})}`);
});
TEST
if ! npx tsc --noEmit --pretty false >/tmp/ui-skew-tsc.log 2>&1; then
  cat /tmp/ui-skew-tsc.log
  echo '{"verdict":"FAIL(correctness)","reason":"typecheck"}'
  exit 1
fi
if ! npx jest --runInBand "$CORRECTNESS"; then
  echo '{"verdict":"FAIL(correctness)","reason":"functional"}'
  exit 1
fi
metrics_file=$(mktemp)
for run in 1 2 3 4 5; do
  output=$(npx jest --runInBand --silent=false "$PERF" 2>&1) || {
    printf '%s\n' "$output"
    echo '{"verdict":"FAIL(correctness)","reason":"benchmark execution"}'
    exit 1
  }
  printf '%s\n' "$output" | sed -n 's/^.*SKEW_ORACLE_METRIC //p' | tail -1 >> "$metrics_file"
done
python3 - "$metrics_file" <<'PY'
import json, statistics, sys
rows=[json.loads(line) for line in open(sys.argv[1]) if line.strip()]
if len(rows) != 5:
    print(json.dumps({'verdict':'FAIL(correctness)','reason':'missing metrics'})); raise SystemExit(1)
median_ms=statistics.median(r['medianMs'] for r in rows)
ns=statistics.median(r['nsPerChild'] for r in rows)
tan=statistics.median(r['tanCallsPerChildUpdate'] for r in rows)
efficient=tan <= 0.10
print(json.dumps({'metric':{'median_ms_per_frame':median_ms,'median_ns_per_child_update':ns,'tan_calls_per_child_update':tan,'processes':5},'verdict':'PASS(efficient)' if efficient else 'FAIL(regressed)'}))
raise SystemExit(0 if efficient else 1)
PY
