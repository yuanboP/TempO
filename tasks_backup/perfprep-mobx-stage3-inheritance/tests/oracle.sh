#!/bin/bash
set -uo pipefail

REPO_ROOT="${REPO_ROOT:-$PWD}"
REWARD_PATH="${VERIFIER_REWARD_PATH:-/logs/verifier/reward.txt}"
TMP_DIR="$(mktemp -d /tmp/perfprep-mobx-oracle.XXXXXX)"
SOURCE_FILE="$REPO_ROOT/packages/mobx/src/core/computedvalue.ts"
PERF_DIR="$REPO_ROOT/packages/mobx/__tests__/perf"
TSCONFIG="$PERF_DIR/tsconfig.decorator.json"
ORACLE_TS="$PERF_DIR/perfprep-stage3-inheritance.ts"

mkdir -p "$(dirname "$REWARD_PATH")"
echo 0 > "$REWARD_PATH"

cleanup() {
    if [[ -f "$TMP_DIR/computedvalue.ts" ]]; then
        cp "$TMP_DIR/computedvalue.ts" "$SOURCE_FILE"
    fi
    if [[ -f "$TMP_DIR/tsconfig.decorator.json" ]]; then
        cp "$TMP_DIR/tsconfig.decorator.json" "$TSCONFIG"
    fi
    rm -f "$ORACLE_TS"
    rm -rf "$TMP_DIR"
}
trap cleanup EXIT

fail() {
    printf '{"verdict":"FAIL(correctness)","error":%s}\n' "$(node -e 'process.stdout.write(JSON.stringify(process.argv[1]))' "$1")"
    exit 1
}

[[ -f "$REPO_ROOT/package.json" ]] || fail "run the oracle from the MobX repository root"
[[ "$(node --version)" == "v24.16.0" ]] || fail "Node.js 24.16.0 is required"

cp "$SOURCE_FILE" "$TMP_DIR/computedvalue.ts"
cp "$TSCONFIG" "$TMP_DIR/tsconfig.decorator.json"

node - "$SOURCE_FILE" <<'NODE' || exit 1
const fs = require("fs")
const file = process.argv[2]
let source = fs.readFileSync(file, "utf8")
const needle = "    constructor(options: IComputedValueOptions<T>) {\n"
if (!source.includes(needle)) {
    console.error(JSON.stringify({ verdict: "FAIL(correctness)", error: "ComputedValue constructor not found" }))
    process.exit(1)
}
source = source.replace(
    needle,
    needle +
        "        ;(globalThis as any).__perfprepComputedValueCreations = " +
        "((globalThis as any).__perfprepComputedValueCreations || 0) + 1\n"
)
fs.writeFileSync(file, source)
NODE

cat > "$ORACLE_TS" <<'TYPESCRIPT'
/* eslint-disable @typescript-eslint/no-require-imports */
import * as path from "path"

const distPath = path.resolve(__dirname, "..", "..", "..", "dist", "mobx.cjs.development.js")
const mobx = require(distPath) as any
const {
    _getAdministration,
    autorun,
    computed,
    isComputedProp,
    isObservableProp,
    makeObservable,
    observable,
    observe,
    runInAction
} = mobx

const INSTANCES = Number(process.env.PERFPREP_INSTANCES || 50_000)
const RUNS = 3
const RE_READS = 5
const GETTERS = ["c0", "c1", "c2", "c3", "c4", "c5", "c6", "c7", "c8", "c9"] as const

function assert(condition: unknown, message: string): asserts condition {
    if (!condition) throw new Error(message)
}

function equal(actual: unknown, expected: unknown, message: string) {
    assert(Object.is(actual, expected), `${message}: expected ${expected}, got ${actual}`)
}

function deepEqual(actual: unknown, expected: unknown, message: string) {
    const actualJson = JSON.stringify(actual)
    const expectedJson = JSON.stringify(expected)
    assert(actualJson === expectedJson, `${message}: expected ${expectedJson}, got ${actualJson}`)
}

class Base {
    @observable accessor base = 1

    @computed
    get total() {
        return this.base * 2
    }
}

class Child extends Base {
    @observable accessor child = 3

    @computed
    override get total() {
        return super.total + this.child
    }
}

class GrandChild extends Child {
    @observable accessor grandChild = 4

    @computed
    override get total() {
        return super.total + this.grandChild
    }
}

class MakeObservableBase {
    @observable accessor value = 2

    @computed
    get doubled() {
        return this.value * 2
    }
}

class MakeObservableChild extends MakeObservableBase {
    @computed
    override get doubled() {
        return super.doubled + 1
    }

    constructor() {
        super()
        makeObservable(this)
    }
}

class WideBase {
    @observable accessor value = 1

    @computed get c0() { return this.value }
    @computed get c1() { return this.value + 1 }
    @computed get c2() { return this.value + 2 }
    @computed get c3() { return this.value + 3 }
    @computed get c4() { return this.value + 4 }
    @computed get c5() { return this.value + 5 }
    @computed get c6() { return this.value + 6 }
    @computed get c7() { return this.value + 7 }
    @computed get c8() { return this.value + 8 }
    @computed get c9() { return this.value + 9 }
}

class WideChild extends WideBase {
    @observable accessor childValue = 1

    @computed
    override get c0() {
        return super.c0 + this.childValue
    }
}

class PlainWide {
    value = 1
    childValue = 1
}

function runCorrectness() {
    const child = new Child()
    equal(isComputedProp(child, "total"), true, "inherited computed property metadata")
    equal(isObservableProp(child, "total"), true, "inherited observable property metadata")
    const observedChildValues: number[] = []
    const disposeObserveChild = observe(child, "total", (change: any) =>
        observedChildValues.push(change.newValue)
    )
    const childValues: number[] = []
    const disposeChild = autorun(() => childValues.push(child.total))
    deepEqual(childValues, [5], "two-level initial value")
    runInAction(() => {
        child.base = 2
    })
    deepEqual(childValues, [5, 7], "two-level base reactivity")
    runInAction(() => {
        child.child = 4
    })
    deepEqual(childValues, [5, 7, 8], "two-level child reactivity")
    deepEqual(observedChildValues, [7, 8], "observe inherited computed before direct read")
    disposeChild()
    disposeObserveChild()

    const grandChild = new GrandChild()
    const grandChildValues: number[] = []
    const disposeGrandChild = autorun(() => grandChildValues.push(grandChild.total))
    deepEqual(grandChildValues, [9], "three-level initial value")
    runInAction(() => {
        grandChild.base = 2
        grandChild.child = 5
        grandChild.grandChild = 7
    })
    deepEqual(grandChildValues, [9, 16], "three-level reactivity")
    disposeGrandChild()

    const interoperable = new MakeObservableChild()
    equal(interoperable.doubled, 5, "makeObservable initial value")
    runInAction(() => {
        interoperable.value = 4
    })
    equal(interoperable.doubled, 9, "makeObservable update")
}

function isComputedValue(value: any) {
    return (
        value &&
        typeof value === "object" &&
        typeof value.get === "function" &&
        typeof value.derivation === "function" &&
        value.observers_ instanceof Set
    )
}

function computedValues(instance: object) {
    const administration = _getAdministration(instance)
    const values = new Set<any>()
    const inspect = (value: any) => {
        if (isComputedValue(value)) values.add(value)
        if (isComputedValue(value?.computed)) values.add(value.computed)
    }
    for (const mapName of ["values_", "computedEntries_", "computedGetterEntries_"]) {
        const map = administration[mapName]
        if (map instanceof Map) {
            for (const value of map.values()) inspect(value)
        }
    }
    return { administration, values }
}

function computedValueCreationCount() {
    return Number((globalThis as any).__perfprepComputedValueCreations || 0)
}

function runAllocationOracle() {
    ;(globalThis as any).__perfprepComputedValueCreations = 0
    const instance = new WideChild()
    const afterConstruction = computedValues(instance)
    const eagerComputedValues = computedValueCreationCount()

    equal(instance.c0, 2, "sparse getter value")
    const afterSparseRead = computedValues(instance)
    const sparseComputedValues = computedValueCreationCount()
    const unreadMaterialized = GETTERS.slice(1).filter(key => {
        const value = afterSparseRead.administration.values_?.get(key)
        return isComputedValue(value)
    })

    let hydratedSum = instance.c0
    for (const key of GETTERS.slice(1)) hydratedSum += (instance as any)[key]
    equal(hydratedSum, 56, "fully hydrated value")
    computedValues(instance)
    const hydratedComputedValues = computedValueCreationCount()

    return {
        eagerComputedValues,
        sparseComputedValues,
        hydratedComputedValues,
        unreadMaterialized
    }
}

function forceGc() {
    if (typeof global.gc !== "function") throw new Error("oracle requires node --expose-gc")
    global.gc()
}

function median(values: number[]) {
    const sorted = [...values].sort((a, b) => a - b)
    return sorted[Math.floor(sorted.length / 2)]
}

type Sample = {
    adjustedConstructHeapMB: number
    postFirstReadAdjustedHeapMB: number
    constructMs: number
    firstReadMs: number
    rereadMs: number
}

function benchmark(hydrateAll: boolean): Sample {
    forceGc()
    const plainHeapBefore = process.memoryUsage().heapUsed
    let plainInstances: PlainWide[] | undefined = new Array(INSTANCES)
    for (let index = 0; index < INSTANCES; index++) plainInstances[index] = new PlainWide()
    forceGc()
    const plainHeap = process.memoryUsage().heapUsed - plainHeapBefore
    if (plainInstances.length !== INSTANCES) throw new Error("plain baseline allocation failed")
    plainInstances = undefined
    forceGc()

    const heapBefore = process.memoryUsage().heapUsed
    const constructStart = performance.now()
    let instances: WideChild[] | undefined = new Array(INSTANCES)
    for (let index = 0; index < INSTANCES; index++) instances[index] = new WideChild()
    const constructMs = performance.now() - constructStart
    forceGc()
    const constructHeap = process.memoryUsage().heapUsed - heapBefore

    let sink = 0
    const firstReadStart = performance.now()
    if (hydrateAll) {
        for (let index = 0; index < INSTANCES; index++) {
            const instance = instances[index]
            for (const key of GETTERS) sink += (instance as any)[key]
        }
    } else {
        for (let index = 0; index < INSTANCES; index++) sink += instances[index].c0
    }
    const firstReadMs = performance.now() - firstReadStart
    forceGc()
    const postFirstReadHeap = process.memoryUsage().heapUsed - heapBefore

    const rereadStart = performance.now()
    for (let pass = 0; pass < RE_READS; pass++) {
        for (let index = 0; index < INSTANCES; index++) sink += instances[index].c0
    }
    const rereadMs = performance.now() - rereadStart
    const expected = INSTANCES * (hydrateAll ? 66 : 12)
    equal(sink, expected, hydrateAll ? "hydrated benchmark sum" : "sparse benchmark sum")

    instances = undefined
    return {
        adjustedConstructHeapMB: (constructHeap - plainHeap) / (1024 * 1024),
        postFirstReadAdjustedHeapMB: (postFirstReadHeap - plainHeap) / (1024 * 1024),
        constructMs,
        firstReadMs,
        rereadMs
    }
}

function runProfile(hydrateAll: boolean) {
    benchmark(hydrateAll)
    const samples: Sample[] = []
    for (let run = 0; run < RUNS; run++) samples.push(benchmark(hydrateAll))
    return {
        adjustedConstructHeapMB: median(samples.map(sample => sample.adjustedConstructHeapMB)),
        postFirstReadAdjustedHeapMB: median(
            samples.map(sample => sample.postFirstReadAdjustedHeapMB)
        ),
        constructMs: median(samples.map(sample => sample.constructMs)),
        firstReadMs: median(samples.map(sample => sample.firstReadMs)),
        rereadMs: median(samples.map(sample => sample.rereadMs))
    }
}

function main() {
    // Evidence mode: a functional failure must surface as FAIL(correctness),
    // never FAIL(regressed). Only a correct-but-slow run yields FAIL(regressed).
    let allocation: ReturnType<typeof runAllocationOracle>
    try {
        runCorrectness()
        allocation = runAllocationOracle()
    } catch (error: any) {
        console.log(
            JSON.stringify({
                verdict: "FAIL(correctness)",
                error: String((error && error.message) || error),
                correctness: "FAIL"
            })
        )
        process.exitCode = 1
        return
    }
    let sparse: ReturnType<typeof runProfile>
    let hydrated: ReturnType<typeof runProfile>
    try {
        sparse = runProfile(false)
        hydrated = runProfile(true)
    } catch (error: any) {
        // Correctness already passed; a failure inside the perf harness is a
        // regression of the measured hot path, not a correctness failure.
        console.log(
            JSON.stringify({
                verdict: "FAIL(regressed)",
                error: String((error && error.message) || error),
                correctness: "PASS"
            })
        )
        process.exitCode = 1
        return
    }
    const efficient =
        allocation.eagerComputedValues === 0 &&
        allocation.sparseComputedValues === 2 &&
        allocation.hydratedComputedValues === 11 &&
        allocation.unreadMaterialized.length === 0
    const result = {
        verdict: efficient ? "PASS(efficient)" : "FAIL(regressed)",
        metric: {
            computed_values_after_construction: allocation.eagerComputedValues,
            computed_values_after_sparse_read: allocation.sparseComputedValues,
            computed_values_after_full_hydration: allocation.hydratedComputedValues,
            unread_getters_materialized: allocation.unreadMaterialized
        },
        workload: { instances: INSTANCES, getters: GETTERS.length, rereads: RE_READS, warmups: 1, runs: RUNS },
        sparse,
        fully_hydrated: hydrated,
        correctness: "PASS"
    }
    console.log(JSON.stringify(result))
    process.exitCode = efficient ? 0 : 1
}

main()

TYPESCRIPT

node - "$TSCONFIG" <<'NODE' || exit 1
const fs = require("fs")
const file = process.argv[2]
const config = JSON.parse(fs.readFileSync(file, "utf8"))
if (!config.include.includes("./perfprep-stage3-inheritance.ts")) {
    config.include.push("./perfprep-stage3-inheritance.ts")
}
fs.writeFileSync(file, JSON.stringify(config, null, 4) + "\n")
NODE

cd "$REPO_ROOT"
npm -w mobx run build || fail "MobX build failed"
./node_modules/.bin/tsc -p "$TSCONFIG" || fail "decorator performance TypeScript build failed"

set +e
node --expose-gc "$PERF_DIR/compiled/perfprep-stage3-inheritance.js"
status=$?
set -e
if [[ $status -eq 0 ]]; then
    echo 1 > "$REWARD_PATH"
fi
exit "$status"
