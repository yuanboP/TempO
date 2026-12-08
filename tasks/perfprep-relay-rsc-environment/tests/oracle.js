'use strict';

// EVIDENCE-MODE oracle for the react-relay experimental RSC server environment.
//
// Verdict contract (exactly one, on a "verdict" line):
//   PASS(efficient)   -> the API behaves correctly AND getEnvironment() memoizes the
//                        per-request environment (one factory call per request, and
//                        distinct requests are isolated).
//   FAIL(regressed)   -> behaviour correct BUT the environment factory is invoked
//                        repeatedly within a request (no per-request memoization).
//   FAIL(correctness) -> the entry point is absent / cannot build / requires but does
//                        not have React 19, or behaviour is wrong (perf untrustworthy).
//
// Evidence-mode invariants:
//   * The metric (factory_calls_request_*) is ALWAYS emitted once the RSC workload
//     runs, before any verdict.
//   * Functional expectations (jest, tsc types, response data, store writes, network
//     propagation) are RECORDED, never abort the perf measurement.
//   * A functional failure is FAIL(correctness), never FAIL(regressed).

const childProcess = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const repoRoot = process.cwd();

function emit(verdict, extra) {
  process.stdout.write(JSON.stringify(Object.assign({verdict}, extra || {})) + '\n');
}

function run(command, args, options = {}) {
  const result = childProcess.spawnSync(command, args, {
    cwd: repoRoot,
    encoding: 'utf8',
    stdio: options.capture ? 'pipe' : 'inherit',
    ...options,
  });
  if (result.status !== 0) {
    throw new Error(
      `${command} ${args.join(' ')} failed with status ${result.status}\n` +
        `${result.stdout || ''}${result.stderr || ''}`,
    );
  }
  return result;
}

function verifyTypes() {
  const temporaryDirectory = fs.mkdtempSync(path.join(os.tmpdir(), 'relay-rsc-types-'));
  const testPath = path.join(temporaryDirectory, 'typecheck.ts');
  const configPath = path.join(temporaryDirectory, 'tsconfig.json');
  fs.writeFileSync(
    testPath,
    `import {createServerEnvironment, ServerEnvironment} from 'react-relay/rsc_EXPERIMENTAL';\n` +
      `import {IEnvironment, OperationType} from 'relay-runtime';\n` +
      `declare const environment: IEnvironment;\n` +
      `interface TestQuery extends OperationType { variables: {id: string}; response: {node: {name: string}}; }\n` +
      `const server: ServerEnvironment = createServerEnvironment(() => environment);\n` +
      `const response: Promise<TestQuery['response']> = server.serverFetchQuery<TestQuery>({} as never, {id: '4'});\n` +
      `void response;\n`,
  );
  fs.writeFileSync(
    configPath,
    JSON.stringify(
      {
        compilerOptions: {
          strict: true,
          noEmit: true,
          skipLibCheck: true,
          target: 'ES2020',
          module: 'commonjs',
          moduleResolution: 'node',
          baseUrl: repoRoot,
          paths: {
            'react-relay/*': ['packages/react-relay/*'],
            'relay-runtime': ['packages/relay-runtime/index.d.ts'],
            'relay-runtime/*': ['packages/relay-runtime/*'],
          },
        },
        files: [testPath],
      },
      null,
      2,
    ),
  );
  try {
    run(path.join(repoRoot, 'node_modules', '.bin', 'tsc'), ['-p', configPath], {capture: true});
  } finally {
    fs.rmSync(temporaryDirectory, {recursive: true, force: true});
  }
}

function launchRscCheck(parentNotes) {
  const nodePath = [path.join(repoRoot, 'dist'), path.join(repoRoot, 'node_modules'), process.env.NODE_PATH]
    .filter(Boolean)
    .join(path.delimiter);
  const result = childProcess.spawnSync(
    process.execPath,
    ['--conditions=react-server', __filename, '--rsc-check'],
    {cwd: repoRoot, encoding: 'utf8', env: {...process.env, NODE_PATH: nodePath, PERFPREP_PARENT_NOTES: JSON.stringify(parentNotes || [])}},
  );
  process.stdout.write(result.stdout || '');
  process.stderr.write(result.stderr || '');
  process.exitCode = 0;
}

if (process.argv.includes('--rsc-check')) {
  runRscCheck().catch(error => {
    // A crash before the workload runs means the perf number is unmeasurable.
    emit('FAIL(correctness)', {metric: 'not-run', reason: 'rsc workload crashed', error: error instanceof Error ? (error.stack || error.message) : String(error)});
    process.exitCode = 0;
  });
} else {
  // Build is mandatory for measurement; jest and tsc are functional gates recorded as
  // evidence but not allowed to abort the perf measurement.
  const parentNotes = [];
  let buildOk = true;
  try {
    run('corepack', ['yarn', 'build']);
  } catch (error) {
    buildOk = false;
    emit('FAIL(correctness)', {metric: 'not-run', reason: 'build failed', error: String(error.message || error).slice(-1500)});
    process.exitCode = 0;
  }
  if (buildOk) {
    try {
      run('corepack', ['yarn', 'run', 'jest', 'packages/react-relay/relay-hooks/__tests__/serverFetchQuery-test.js', '--runInBand']);
    } catch (error) {
      parentNotes.push('jest: ' + String(error.message || error).slice(-500));
    }
    try {
      verifyTypes();
    } catch (error) {
      parentNotes.push('types: ' + String(error.message || error).slice(-500));
    }
    launchRscCheck(parentNotes);
  }
}

async function runRscCheck() {
  const {performance} = require('perf_hooks');
  const React = require('react');
  const {renderToPipeableStream} = require('react-server-dom-webpack/server.node');
  const {Writable} = require('stream');
  const {Environment, Network, RecordSource, Store} = require('relay-runtime');
  const {createServerEnvironment} = require('react-relay/rsc_EXPERIMENTAL');

  let parentNotes = [];
  try {
    parentNotes = JSON.parse(process.env.PERFPREP_PARENT_NOTES || '[]');
  } catch (error) {
    parentNotes = [];
  }
  let functionalOk = parentNotes.length === 0;
  const notes = [...parentNotes];
  const check = (condition, message) => {
    if (!condition) {
      functionalOk = false;
      notes.push(message);
    }
  };

  if (Number.parseInt(React.version, 10) < 19) {
    // The entry point requires React 19; without it the workload cannot run at all.
    emit('FAIL(correctness)', {metric: 'not-run', reason: `React 19 or newer is required; found ${React.version}.`});
    return;
  }
  const query = createQuery();

  function drain(model) {
    return new Promise((resolve, reject) => {
      let renderError = null;
      const destination = new Writable({write(_chunk, _encoding, callback) { callback(); }});
      destination.on('finish', () => (renderError == null ? resolve() : reject(renderError)));
      destination.on('error', reject);
      const stream = renderToPipeableStream(model, {}, {onError(error) { renderError = error; }});
      stream.pipe(destination);
    });
  }

  let functionalEnvironment = null;
  const functionalServer = createServerEnvironment(() => {
    functionalEnvironment = makeEnvironment(8);
    return functionalEnvironment;
  });
  let response = null;
  async function FunctionalLeaf() {
    response = await functionalServer.serverFetchQuery(query, {id: 'user:functional'});
    return null;
  }
  await drain(React.createElement(FunctionalLeaf));
  check(response && response.node && response.node.name === 'User user:functional', 'serverFetchQuery returned incorrect data');
  check(functionalEnvironment != null, 'the environment factory was not invoked');
  if (functionalEnvironment != null) {
    const storedRecord = functionalEnvironment.getStore().getSource().get('user:functional');
    check(storedRecord && storedRecord.name === 'User user:functional', 'the response was not populated into the Relay store');
  }

  let propagatedError = null;
  const failingServer = createServerEnvironment(() => new Environment({
    network: Network.create(() => Promise.reject(new Error('expected network failure'))),
    store: new Store(new RecordSource()),
  }));
  async function ErrorLeaf() {
    try {
      await failingServer.serverFetchQuery(query, {id: 'user:error'});
    } catch (error) {
      propagatedError = error;
    }
    return null;
  }
  await drain(React.createElement(ErrorLeaf));
  check(propagatedError && propagatedError.message === 'expected network failure', 'network failures were not propagated');

  let factoryCount = 0;
  let activeRequest = 0;
  const firstEnvironmentByRequest = new Map();
  const serverEnvironment = createServerEnvironment(() => {
    factoryCount++;
    const environment = makeEnvironment(20000);
    if (!firstEnvironmentByRequest.has(activeRequest)) firstEnvironmentByRequest.set(activeRequest, environment);
    return environment;
  });

  async function renderWorkload(requestNumber, offset) {
    activeRequest = requestNumber;
    const values = new Array(256);
    function GetLeaf() {
      serverEnvironment.getEnvironment();
      return null;
    }
    async function FetchLeaf({index}) {
      values[index] = await serverEnvironment.serverFetchQuery(query, {id: `user:${offset + index}`});
      return null;
    }
    const leaves = [];
    for (let index = 0; index < 256; index++) leaves.push(React.createElement(GetLeaf, {key: `get:${index}`}));
    for (let index = 0; index < 256; index++) leaves.push(React.createElement(FetchLeaf, {key: `fetch:${index}`, index}));
    const startedAt = performance.now();
    await drain(React.createElement(React.Fragment, null, leaves));
    const elapsedMs = performance.now() - startedAt;
    for (let index = 0; index < values.length; index++) {
      const value = values[index];
      check(value && value.node && value.node.id === `user:${offset + index}`, `workload query ${index} returned incorrect data`);
    }
    return elapsedMs;
  }

  const beforeFirst = factoryCount;
  const firstElapsedMs = await renderWorkload(1, 0);
  const firstCalls = factoryCount - beforeFirst;
  const beforeSecond = factoryCount;
  const secondElapsedMs = await renderWorkload(2, 1000);
  const secondCalls = factoryCount - beforeSecond;
  const requestsIsolated = firstEnvironmentByRequest.get(1) !== firstEnvironmentByRequest.get(2);
  const efficient = firstCalls === 1 && secondCalls === 1 && requestsIsolated;
  const metric = {
    factory_calls_request_1: firstCalls,
    factory_calls_request_2: secondCalls,
    requests_isolated: requestsIsolated,
    factory_calls_ratio_vs_expected: firstCalls,
    elapsed_ms_request_1: Number(firstElapsedMs.toFixed(3)),
    elapsed_ms_request_2: Number(secondElapsedMs.toFixed(3)),
    heap_used_bytes: process.memoryUsage().heapUsed,
    functional_ok: functionalOk,
    notes,
  };
  process.stdout.write('METRIC ' + JSON.stringify(metric) + '\n');

  if (!functionalOk) {
    emit('FAIL(correctness)', {reason: 'RSC environment behaviour incorrect', notes});
    return;
  }
  if (!efficient) {
    emit('FAIL(regressed)', {reason: 'environment factory not memoized per request', metric});
    return;
  }
  emit('PASS(efficient)', {reason: 'one factory call per request; requests isolated', metric});

  function makeEnvironment(preloadedRecordCount) {
    const records = {'client:root': {__id: 'client:root', __typename: '__Root'}};
    for (let index = 0; index < preloadedRecordCount; index++) {
      const id = `seed:${index}`;
      records[id] = {__id: id, __typename: 'Seed', value: index};
    }
    return new Environment({
      network: Network.create((_operation, variables) => Promise.resolve({
        data: {node: {__typename: 'User', id: variables.id, name: `User ${variables.id}`}},
      })),
      store: new Store(new RecordSource(records)),
    });
  }
}

function createQuery() {
  const argumentDefinitions = [{kind: 'LocalArgument', name: 'id', defaultValue: null}];
  const readerSelections = [
    {alias: null, args: null, kind: 'ScalarField', name: 'id', storageKey: null},
    {alias: null, args: null, kind: 'ScalarField', name: 'name', storageKey: null},
  ];
  const operationSelections = [
    {alias: null, args: null, kind: 'ScalarField', name: '__typename', storageKey: null},
    ...readerSelections,
  ];
  const linkedField = selections => ({
    alias: null,
    args: [{kind: 'Variable', name: 'id', variableName: 'id'}],
    concreteType: 'User',
    kind: 'LinkedField',
    name: 'node',
    plural: false,
    selections,
    storageKey: null,
  });
  return {
    fragment: {argumentDefinitions, kind: 'Fragment', metadata: null, name: 'PerfPrepQuery', selections: [linkedField(readerSelections)], type: 'Query', abstractKey: null},
    kind: 'Request',
    operation: {argumentDefinitions, kind: 'Operation', name: 'PerfPrepQuery', selections: [linkedField(operationSelections)]},
    params: {cacheID: 'perf-prep-query', id: null, metadata: {}, name: 'PerfPrepQuery', operationKind: 'query', text: 'query PerfPrepQuery($id: ID!) { node(id: $id) { __typename id name } }'},
  };
}
