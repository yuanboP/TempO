import { spawnSync } from 'node:child_process'
import { unlinkSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'

const appRoot = process.env.APP_DIR ?? '/app'
const core = await import(
  pathToFileURL(join(appRoot, 'packages/query-core/src/index.ts')).href
)
const QueryClient = core.QueryClient
const streamedQuery = core.experimental_streamedQuery

const CHUNK_COUNT = 256
const CAREFUL_CONTROL = CHUNK_COUNT * 2
const NAIVE_CONTROL = (CHUNK_COUNT * (CHUNK_COUNT + 1)) / 2
const MAX_REDUCER_CALLS = CHUNK_COUNT * 10

type Verdict = 'PASS(efficient)' | 'FAIL(regressed)' | 'FAIL(correctness)'

function assert(condition: unknown, message: string): asserts condition {
  if (!condition) throw new Error(message)
}

function equal(actual: unknown, expected: unknown, label: string) {
  const actualJson = JSON.stringify(actual)
  const expectedJson = JSON.stringify(expected)
  assert(actualJson === expectedJson, `${label}: expected ${expectedJson}, got ${actualJson}`)
}

function iterable<T>(values: readonly T[]): AsyncIterable<T> {
  return {
    async *[Symbol.asyncIterator]() {
      for (const value of values) yield value
    },
  }
}

async function fetchValue<T>(
  client: InstanceType<typeof QueryClient>,
  key: readonly unknown[],
  queryFn: (...args: any[]) => Promise<T>,
): Promise<T> {
  return client.fetchQuery({ queryKey: key, queryFn })
}

function verifyTypes() {
  const root = appRoot
  const typecheckPath = join(root, '.streamed-query-oracle-types.ts')
  const source = `
declare global { const process: { env: Record<string, string | undefined> } }
export {}
import { experimental_streamedQuery as streamedQuery } from './packages/query-core/src/index.ts'

const valid = streamedQuery({
  queryFn: async function* () { yield { amount: 2 } },
  initialValue: { total: 0 },
  reducer: (acc, chunk) => ({ total: acc.total + chunk.amount }),
})

const typedResult: { total: number } = null as unknown as Awaited<ReturnType<typeof valid>>
void typedResult

streamedQuery({
  queryFn: async function* () { yield 1 },
  // @ts-expect-error a custom reducer requires an initialValue
  reducer: (acc: number, chunk: number) => acc + chunk,
})
`

  writeFileSync(typecheckPath, source)
  try {
    const check = spawnSync(
      'tsc',
      [
        '--noEmit', '--skipLibCheck', '--strict', 'false', '--module', 'ESNext',
        '--moduleResolution', 'Bundler', '--target', 'ES2022',
        '--lib', 'ES2022,DOM,DOM.Iterable', '--allowImportingTsExtensions',
        typecheckPath,
      ],
      { cwd: root, encoding: 'utf8', timeout: 60_000 },
    )
    assert(!check.error, `type verifier failed: ${check.error?.message}`)
    assert(check.signal === null, `type verifier terminated by ${check.signal}`)
    const diagnostics = `${check.stdout}${check.stderr}`
      .split('\n')
      .filter((line) => line.startsWith('.streamed-query-oracle-types.ts'))
    assert(diagnostics.length === 0, `public TypeScript API mismatch: ${diagnostics.join(' | ')}`)
  } finally {
    unlinkSync(typecheckPath)
  }
}

async function verifyFunctionality() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: Infinity } },
  })

  try {
    const defaultResult = await fetchValue(
      client,
      ['default'],
      streamedQuery({ queryFn: () => iterable([1, 2, 3]) }),
    )
    equal(defaultResult, [1, 2, 3], 'default array accumulation')

    const objectResult = await fetchValue(
      client,
      ['object'],
      streamedQuery({
        queryFn: () => iterable([{ amount: 2 }, { amount: 5 }, { amount: 7 }]),
        initialValue: { total: 10, count: 0 },
        reducer: (accumulator, chunk) => ({
          total: accumulator.total + chunk.amount,
          count: accumulator.count + 1,
        }),
      }),
    )
    equal(objectResult, { total: 24, count: 3 }, 'custom object accumulation')

    for (const mode of ['append', 'reset', 'replace'] as const) {
      let round = 0
      const key = ['refetch', mode]
      const queryFn = streamedQuery({
        queryFn: () => iterable(round++ === 0 ? [1, 2] : [4, 5]),
        refetchMode: mode,
        initialValue: 0,
        reducer: (total, chunk) => total + chunk,
      })

      const first = await fetchValue(client, key, queryFn)
      const second = await fetchValue(client, key, queryFn)
      equal(first, 3, `${mode} first fetch`)
      equal(second, mode === 'append' ? 12 : 9, `${mode} refetch`)
    }
  } finally {
    client.clear()
  }
}

function verifyControls() {
  const chunks = Array.from({ length: CHUNK_COUNT }, (_, index) => index + 1)
  let careful = 0
  let naive = 0
  let carefulResult = 0

  const carefulReducer = (total: number, chunk: number) => {
    careful++
    return total + chunk
  }
  for (const chunk of chunks) {
    carefulResult = carefulReducer(carefulResult, chunk)
    carefulReducer(carefulResult, chunk)
  }

  const naiveReducer = (total: number, chunk: number) => {
    naive++
    return total + chunk
  }
  let naiveResult = 0
  for (let end = 1; end <= chunks.length; end++) {
    naiveResult = chunks.slice(0, end).reduce(naiveReducer, 0)
  }

  const expectedSum = (CHUNK_COUNT * (CHUNK_COUNT + 1)) / 2
  assert(carefulResult === expectedSum, 'careful control produced the wrong result')
  assert(naiveResult === expectedSum, 'naive control produced the wrong result')
  assert(careful === CAREFUL_CONTROL, 'careful control reducer spy is not live')
  assert(naive === NAIVE_CONTROL, 'naive control reducer spy is not live')
  assert(naive / careful >= 5, 'control separation is below 5x')
  assert(MAX_REDUCER_CALLS / careful >= 5, 'efficient-side threshold margin is below 5x')
  assert(naive / MAX_REDUCER_CALLS >= 5, 'regressed-side threshold margin is below 5x')
}

async function measureCandidate(): Promise<number> {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: Infinity } },
  })
  let reducerCalls = 0

  try {
    const result = await fetchValue(
      client,
      ['metric'],
      streamedQuery({
        queryFn: () => iterable(
          Array.from({ length: CHUNK_COUNT }, (_, index) => index + 1),
        ),
        initialValue: 0,
        reducer: (total, chunk) => {
          reducerCalls++
          return total + chunk
        },
      }),
    )

    equal(result, (CHUNK_COUNT * (CHUNK_COUNT + 1)) / 2, 'metric workload result')
    assert(reducerCalls > 0, 'candidate reducer counter is not live')
    return reducerCalls
  } finally {
    client.clear()
  }
}

async function main(): Promise<{ verdict: Verdict; note?: string }> {
  try {
    verifyTypes()
    await verifyFunctionality()
    verifyControls()
    const reducerCalls = await measureCandidate()

    return reducerCalls > MAX_REDUCER_CALLS
      ? { verdict: 'FAIL(regressed)', note: `reducer_calls=${reducerCalls} limit=${MAX_REDUCER_CALLS}` }
      : { verdict: 'PASS(efficient)', note: `reducer_calls=${reducerCalls} limit=${MAX_REDUCER_CALLS}` }
  } catch (error) {
    return {
      verdict: 'FAIL(correctness)',
      note: error instanceof Error ? error.message : String(error),
    }
  }
}

const result = await main()
if (result.note) console.log(`note: ${result.note.replaceAll('\n', ' ')}`)
console.log(result.verdict)
