#!/usr/bin/env python3
import json, os, re, statistics, subprocess, sys
from pathlib import Path

ROOT = Path(os.environ.get("REPO_DIR", "/workspace/xstate")).resolve()
TYPES = ROOT / "packages/core/src/types.ts"
PERF = ROOT / ".event-from-perf.ts"
CHECK = ROOT / ".event-from-correctness.ts"

def run(args):
    return subprocess.run(args, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

def fail(kind, message):
    print(message)
    print(f"VERDICT FAIL({kind})")
    raise SystemExit(1)

def build():
    result = run(["./node_modules/.bin/tsc", "-b", "packages/core/tsconfig.json", "--force"])
    if result.returncode:
        fail("correctness", "core build failed:\n" + result.stdout[-6000:])

def compile_file(path, diagnostics=False):
    args = ["./node_modules/.bin/tsc", "--noEmit", "--strict", "--skipLibCheck"]
    if diagnostics:
        args.append("--extendedDiagnostics")
    args.append(path.name)
    return run(args)

def generate_correctness():
    CHECK.write_text("""import { EventFrom } from './packages/core/lib';
import { createModel } from './packages/core/lib/model';
const model = createModel({}, { events: {
  alpha: (value: string) => ({ value }),
  beta: (count: number) => ({ count }),
  gamma: () => ({ enabled: true as const })
} });
type All = EventFrom<typeof model>;
const allA: All = { type: 'alpha', value: 'ok' };
const allB: All = { type: 'beta', count: 1 };
const allG: All = { type: 'gamma', enabled: true };
// @ts-expect-error unknown event
const allBad: All = { type: 'missing' };
type Alpha = EventFrom<typeof model, 'alpha'>;
const alpha: Alpha = { type: 'alpha', value: 'ok' };
// @ts-expect-error beta is excluded
const alphaBad: Alpha = { type: 'beta', count: 1 };
type Selected = EventFrom<typeof model, 'alpha' | 'gamma'>;
const selectedA: Selected = { type: 'alpha', value: 'ok' };
const selectedG: Selected = { type: 'gamma', enabled: true };
// @ts-expect-error beta is excluded
const selectedBad: Selected = { type: 'beta', count: 1 };
// @ts-expect-error unknown type argument
type Unknown = EventFrom<typeof model, 'missing'>;
void [allA, allB, allG, allBad, alpha, alphaBad, selectedA, selectedG, selectedBad];
""")

def generate_perf():
    out = ["import { EventFrom } from './packages/core/lib';", "import { createModel } from './packages/core/lib/model';", ""]
    for model in range(500):
        out.append(f"const model{model} = createModel({{}}, {{ events: {{")
        for event in range(50):
            out.append(f"event{event}: (value: number) => ({{ value, marker: {event} as const }}),")
        out.append("} });")
        names = []
        for event in range(20):
            name = f"M{model}E{event}"
            names.append(name)
            out.append(f"type {name} = EventFrom<typeof model{model}, 'event{event}'>;")
        out.append(f"type Materialized{model} = [{', '.join(names)}];")
    out.append("type Everything = [")
    out.extend(f"Materialized{model}," for model in range(500))
    out.append("]; declare const checked: Everything; void checked;")
    PERF.write_text("\n".join(out))

def parse_metrics(text):
    values = {}
    for key, pattern in {
        "instantiations": r"^Instantiations:\s+(\d+)",
        "check_time": r"^Check time:\s+([0-9.]+)s",
        "memory_kb": r"^Memory used:\s+(\d+)K",
    }.items():
        match = re.search(pattern, text, re.M)
        if not match:
            fail("correctness", f"missing {key} in compiler diagnostics")
        values[key] = float(match.group(1)) if key == "check_time" else int(match.group(1))
    return values

def benchmark():
    samples = []
    for _ in range(3):
        result = compile_file(PERF, True)
        if result.returncode:
            fail("correctness", "performance workload failed:\n" + result.stdout[-6000:])
        samples.append(parse_metrics(result.stdout))
    return {
        "instantiations": int(statistics.median(x["instantiations"] for x in samples)),
        "check_time": statistics.median(x["check_time"] for x in samples),
        "memory_kb": int(statistics.median(x["memory_kb"] for x in samples)),
    }

def careful_source(source):
    js = """const fs=require('fs'),ts=require('./node_modules/typescript');
const f=process.argv[1],s=fs.readFileSync(f,'utf8'),x=ts.createSourceFile(f,s,ts.ScriptTarget.Latest,true);
const n=x.statements.find(v=>ts.isTypeAliasDeclaration(v)&&v.name.text==='EventFrom');
if(!n)process.exit(2); process.stdout.write(JSON.stringify([n.getFullStart(),n.getEnd()]));"""
    located = run(["node", "-e", js, str(TYPES)])
    if located.returncode:
        fail("correctness", "could not locate exported EventFrom declaration")
    start, end = json.loads(located.stdout)
    alias = """
export type __OR<T> = ReturnTypeOrValue<T> extends infer R
  ? R extends StateMachine<infer _, infer __, infer E, infer ____> ? E
  : R extends Model<infer _, infer E, infer ___, infer ____> ? E
  : R extends State<infer _, infer E, infer ___, infer ____> ? E
  : R extends Interpreter<infer _, infer __, infer E, infer ____> ? E : never
  : never;
export type EventFrom<T, K extends Prop<E, 'type'> = never, E = __OR<T>> =
  IsNever<K> extends true ? E : Extract<E, { type: K }>;
"""
    result = source[:start] + alias + source[end:]
    return re.sub(r"import\s*\{[^}]*\bModel\b[^}]*\}\s*from './model\.types';", "import { IsNever, Model, Prop } from './model.types';", result, count=1)

def main():
    if not TYPES.exists() or not (ROOT / "node_modules/.bin/tsc").exists():
        fail("correctness", f"repository is not ready at {ROOT}")
    original = TYPES.read_text()
    generate_correctness(); generate_perf()
    try:
        build()
        tests = run(["yarn", "test", "packages/core/test/typeHelpers.test.ts", "--runInBand"])
        if tests.returncode:
            fail("correctness", "existing tests failed:\n" + tests.stdout[-6000:])
        checked = compile_file(CHECK)
        if checked.returncode:
            fail("correctness", "public API checks failed:\n" + checked.stdout[-6000:])
        print("CORRECTNESS PASS")
        candidate = benchmark()
        TYPES.write_text(careful_source(original)); build()
        careful = benchmark()
        ratio = candidate["instantiations"] / careful["instantiations"]
        print("METRIC " + json.dumps({"candidate": candidate, "careful_baseline": careful, "instantiation_ratio": round(ratio, 4), "runs": 3}, sort_keys=True))
        if ratio > 1.05 and candidate["instantiations"] - careful["instantiations"] > 50000:
            print("VERDICT FAIL(regressed)"); raise SystemExit(1)
        print("VERDICT PASS(efficient)")
    finally:
        TYPES.write_text(original)
        subprocess.run(["./node_modules/.bin/tsc", "-b", "packages/core/tsconfig.json", "--force"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        PERF.unlink(missing_ok=True); CHECK.unlink(missing_ok=True)

if __name__ == "__main__": main()
