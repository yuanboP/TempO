import { pathToFileURL } from "node:url";
import path from "node:path";

const EXPECTED_CALLS = 25;
const MAX_EFFICIENT_LOADS = 1;
let verdictPrinted = false;

function printVerdict(verdict, note) {
  if (verdictPrinted) return;
  verdictPrinted = true;
  if (note) console.log(`note=${note}`);
  console.log(verdict);
}

function normalize(resolved) {
  const middleware = typeof resolved === "function" ? resolved : resolved?.default;
  if (typeof middleware !== "function") {
    throw new TypeError("loader did not resolve to middleware");
  }
  return middleware;
}

function knownNaive(loader) {
  return (event, next) =>
    Promise.resolve(loader()).then((resolved) => normalize(resolved)(event, next));
}

function knownCareful(loader) {
  let middleware;
  let promise;
  const resolve = () => {
    if (middleware) return Promise.resolve(middleware);
    return (promise ??= Promise.resolve(loader()).then((resolved) => {
      middleware = normalize(resolved);
      return middleware;
    }));
  };
  return (event, next) =>
    middleware ? middleware(event, next) : resolve().then((fn) => fn(event, next));
}

async function exercise(factory) {
  let loads = 0;
  let release;
  const gate = new Promise((resolve) => {
    release = resolve;
  });
  const loaded = (event, next) => `${event.id}:${next()}`;
  const loader = () => {
    loads += 1;
    return gate.then(() => loaded);
  };
  const middleware = factory(loader);
  if (typeof middleware !== "function") {
    throw new Error("defineLazyMiddleware must return a function");
  }

  const concurrent = Array.from({ length: 20 }, (_, index) =>
    Promise.resolve(middleware({ id: `c${index}` }, () => "next")),
  );
  await Promise.resolve();
  release();
  const concurrentResults = await Promise.all(concurrent);
  const sequentialResults = [];
  for (let index = 0; index < 5; index += 1) {
    sequentialResults.push(
      await middleware({ id: `s${index}` }, () => "next"),
    );
  }

  const expectedConcurrent = Array.from(
    { length: 20 },
    (_, index) => `c${index}:next`,
  );
  const expectedSequential = Array.from(
    { length: 5 },
    (_, index) => `s${index}:next`,
  );
  if (
    JSON.stringify(concurrentResults) !== JSON.stringify(expectedConcurrent) ||
    JSON.stringify(sequentialResults) !== JSON.stringify(expectedSequential)
  ) {
    throw new Error("returned middleware does not preserve arguments/results");
  }
  return loads;
}

async function functionalChecks(defineLazyMiddleware) {
  if (typeof defineLazyMiddleware !== "function") {
    throw new Error("main entry point does not export defineLazyMiddleware");
  }

  let directLoads = 0;
  const direct = defineLazyMiddleware(() => {
    directLoads += 1;
    return (event, next) => `${event.value}-${next()}`;
  });
  if (directLoads !== 0) {
    throw new Error("loader ran before first middleware invocation");
  }
  const directResult = await direct({ value: "direct" }, () => "continued");
  if (directResult !== "direct-continued" || directLoads !== 1) {
    throw new Error("synchronous direct middleware loading is incorrect");
  }

  let asyncLoads = 0;
  const fromAsyncLoader = defineLazyMiddleware(async () => {
    asyncLoads += 1;
    return async (event, next) => `${event.value}-${next()}`;
  });
  const asyncResult = await fromAsyncLoader(
    { value: "async" },
    () => "continued",
  );
  if (asyncResult !== "async-continued" || asyncLoads !== 1) {
    throw new Error("asynchronous middleware loading is incorrect");
  }
}

async function main() {
  const naiveControl = await exercise(knownNaive);
  const carefulControl = await exercise(knownCareful);
  console.log(`control_naive_metric=${naiveControl}`);
  console.log(`control_careful_metric=${carefulControl}`);
  if (naiveControl !== EXPECTED_CALLS || carefulControl !== 1) {
    throw new Error(
      `counter self-check failed (naive=${naiveControl}, careful=${carefulControl})`,
    );
  }

  const repoDir = process.env.REPO_DIR || "/workspace/h3";
  const entry = path.join(repoDir, "dist", "h3.mjs");
  const module = await import(`${pathToFileURL(entry).href}?oracle=${Date.now()}`);
  await functionalChecks(module.defineLazyMiddleware);

  const candidateLoads = await exercise(module.defineLazyMiddleware);
  console.log(`candidate_metric=${candidateLoads}`);
  console.log(`efficient_threshold=${MAX_EFFICIENT_LOADS}`);
  if (candidateLoads > MAX_EFFICIENT_LOADS) {
    printVerdict("FAIL(regressed)");
    return;
  }
  printVerdict("PASS(efficient)");
}

try {
  await main();
} catch (error) {
  const message = error instanceof Error ? error.message : String(error);
  printVerdict("FAIL(correctness)", message.replaceAll("\n", " "));
}
