#!/usr/bin/env node
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import inspector from "node:inspector";
import path from "node:path";
import { pathToFileURL } from "node:url";

const repoDir = process.env.TASK_REPO_DIR ?? "/workspace/crystal";
const rewardPath = "/logs/verifier/reward.txt";
const packageDir = path.join(repoDir, "graphile-build/graphile-build-pg");
const lookupCount = 5_000;
const codecCount = 10_000;
const efficientOperationLimit = 500_000;
const expectedCarefulOperations = 5_000;
const expectedNaiveOperations = 25_000_000;
let finished = false;

function finish(reward, verdict, details) {
  if (finished) return;
  finished = true;
  console.log(`${verdict} ${JSON.stringify(details)}`);
  try {
    fs.mkdirSync(path.dirname(rewardPath), { recursive: true });
    fs.writeFileSync(rewardPath, `${reward}\n`);
  } catch {
    // Running outside Harbor is supported for task validation.
  }
  process.exit(reward === 1 ? 0 : 1);
}

function correctnessFailure(note, details = {}) {
  finish(0, "FAIL(correctness)", {
    candidateLookupOperations: null,
    efficientOperationLimit,
    expectedCarefulOperations,
    expectedNaiveOperations,
    note,
    ...details,
  });
}

process.once("SIGTERM", () => correctnessFailure("oracle received SIGTERM before measurement completed"));
process.once("SIGINT", () => correctnessFailure("oracle received SIGINT before measurement completed"));
process.once("uncaughtException", (error) =>
  correctnessFailure("uncaught oracle error", {
    error: error instanceof Error ? error.stack ?? error.message : String(error),
  }),
);
process.once("unhandledRejection", (error) =>
  correctnessFailure("unhandled oracle rejection", {
    error: error instanceof Error ? error.stack ?? error.message : String(error),
  }),
);

function pgCodec(name, serviceName, schemaName, typeName) {
  return {
    name,
    extensions: {
      pg: {
        ...(serviceName === undefined ? null : { serviceName }),
        schemaName,
        name: typeName,
      },
    },
  };
}

function packageEntry(packageJson) {
  function importTarget(value) {
    if (typeof value === "string") return value;
    if (value && typeof value === "object") {
      return importTarget(value.import) ?? importTarget(value.default) ?? importTarget(value.node);
    }
    return undefined;
  }
  return (
    importTarget(packageJson.exports?.["."]) ??
    importTarget(packageJson.exports) ??
    packageJson.module ??
    packageJson.main
  );
}

function exportedBuildHooks(moduleNamespace) {
  const hooks = [];
  const seen = new Set();
  function visit(value) {
    if (value == null || (typeof value !== "object" && typeof value !== "function")) return;
    if (seen.has(value)) return;
    seen.add(value);
    const hook = value?.schema?.hooks?.build;
    if (typeof hook === "function" && !hooks.includes(hook)) hooks.push(hook);
    if (Array.isArray(value)) {
      for (const item of value) visit(item);
    } else {
      for (const key of ["plugins", "extends", "presets", "default"]) {
        if (key in value) visit(value[key]);
      }
    }
  }
  for (const value of Object.values(moduleNamespace)) visit(value);
  return hooks;
}

function installLookup(build, hooks) {
  const errors = [];
  for (const hook of hooks) {
    const candidate = {
      ...build,
      input: build.input,
      pgCodecs: build.pgCodecs,
    };
    try {
      const returned = hook(candidate);
      const installed = returned ?? candidate;
      if (typeof installed.getPgCodecByDatabaseName === "function") return installed;
      if (typeof candidate.getPgCodecByDatabaseName === "function") return candidate;
    } catch (error) {
      errors.push(error instanceof Error ? error.message : String(error));
    }
  }
  throw new Error(
    `No publicly exported schema build hook installed getPgCodecByDatabaseName` +
      (errors.length ? `; hook errors: ${errors.join(" | ")}` : ""),
  );
}

function functionalCorpus() {
  const direct = pgCodec("direct_codec", "svc", "direct_schema", "direct_type");
  const defaultService = pgCodec(
    "default_service_codec",
    undefined,
    "public",
    "default_service_type",
  );
  const resource = pgCodec("resource_codec", "svc", "resource_schema", "resource_type");
  const parameter = pgCodec("parameter_codec", "svc", "parameter_schema", "parameter_type");
  const array = pgCodec("array_codec", "svc", "nested_schema", "array_type");
  const attribute = pgCodec("attribute_codec", "svc", "nested_schema", "attribute_type");
  const domain = pgCodec("domain_codec", "svc", "nested_schema", "domain_type");
  const range = pgCodec("range_codec", "svc", "nested_schema", "range_type");
  const root = {
    ...pgCodec("root_codec", "svc", "nested_schema", "root_type"),
    arrayOfCodec: array,
    attributes: { field: { codec: attribute } },
    domainOfCodec: domain,
    rangeOfCodec: range,
  };
  return {
    build: {
      input: {
        pgRegistry: {
          pgResources: {
            test_resource: {
              name: "test_resource",
              codec: resource,
              parameters: [{ codec: parameter }],
            },
          },
        },
      },
      pgCodecs: { direct, defaultService, root },
    },
    expected: [
      ["svc", "direct_schema", "direct_type", direct],
      ["main", "public", "default_service_type", defaultService],
      ["svc", "resource_schema", "resource_type", resource],
      ["svc", "parameter_schema", "parameter_type", parameter],
      ["svc", "nested_schema", "array_type", array],
      ["svc", "nested_schema", "attribute_type", attribute],
      ["svc", "nested_schema", "domain_type", domain],
      ["svc", "nested_schema", "range_type", range],
    ],
  };
}

function syntheticCorpus() {
  const codecs = [];
  const pgCodecs = Object.create(null);
  const rows = [];
  const index = new Map();
  const queries = [];
  const schemas = 20;
  const types = 50;
  for (let itemIndex = 0; itemIndex < codecCount; itemIndex++) {
    const serviceIndex = Math.floor(itemIndex / (schemas * types));
    const remainder = itemIndex % (schemas * types);
    const schemaIndex = Math.floor(remainder / types);
    const typeIndex = remainder % types;
    const serviceName = `svc${serviceIndex}`;
    const schemaName = `schema${schemaIndex}`;
    const typeName = `type${typeIndex}`;
    const codec = pgCodec(`codec_${serviceIndex}_${schemaIndex}_${typeIndex}`, serviceName, schemaName, typeName);
    codecs.push(codec);
    pgCodecs[codec.name] = codec;
    rows.push([serviceName, schemaName, typeName, codec]);
    index.set(`${serviceName}\0${schemaName}\0${typeName}`, codec);
  }
  for (let queryIndex = 0; queryIndex < lookupCount; queryIndex++) {
    const itemIndex = (queryIndex * 7919) % codecCount;
    const remainder = itemIndex % (schemas * types);
    queries.push([
      `svc${Math.floor(itemIndex / (schemas * types))}`,
      `schema${Math.floor(remainder / types)}`,
      `type${remainder % types}`,
      codecs[itemIndex],
    ]);
  }
  return {
    build: { input: { pgRegistry: { pgResources: {} } }, pgCodecs },
    codecs,
    index,
    queries,
    rows,
  };
}

const inspectorPost = (session, method, parameters = {}) =>
  new Promise((resolve, reject) =>
    session.post(method, parameters, (error, result) => (error ? reject(error) : resolve(result))),
  );

function coverageOperations(result, urlPredicate) {
  let operations = 0;
  let scripts = 0;
  for (const script of result) {
    if (!urlPredicate(script.url)) continue;
    scripts++;
    for (const fn of script.functions) {
      for (const range of fn.ranges) operations += range.count;
    }
  }
  return { operations, scripts };
}

async function measuredCoverage(run, urlPredicate) {
  const session = new inspector.Session();
  session.connect();
  try {
    await inspectorPost(session, "Profiler.enable");
    await inspectorPost(session, "Profiler.startPreciseCoverage", {
      callCount: true,
      detailed: true,
      allowTriggeredUpdates: false,
    });
    await run();
    const coverage = await inspectorPost(session, "Profiler.takePreciseCoverage");
    return coverageOperations(coverage.result, urlPredicate);
  } finally {
    try {
      await inspectorPost(session, "Profiler.stopPreciseCoverage");
    } catch {}
    session.disconnect();
  }
}

async function measuredCandidate(build, hooks, queries, urlPredicate) {
  const session = new inspector.Session();
  session.connect();
  try {
    await inspectorPost(session, "Profiler.enable");
    await inspectorPost(session, "Profiler.startPreciseCoverage", {
      callCount: true, detailed: true, allowTriggeredUpdates: false,
    });
    const measuredBuild = installLookup(build, hooks);
    await inspectorPost(session, "Profiler.takePreciseCoverage");
    await runLookups(
      (serviceName, schemaName, typeName) =>
        measuredBuild.getPgCodecByDatabaseName(serviceName, schemaName, typeName),
      queries,
    );
    const coverage = await inspectorPost(session, "Profiler.takePreciseCoverage");
    return coverageOperations(coverage.result, urlPredicate);
  } finally {
    try { await inspectorPost(session, "Profiler.stopPreciseCoverage"); } catch {}
    session.disconnect();
  }
}

async function runLookups(lookup, queries) {
  for (const [serviceName, schemaName, typeName, expected] of queries) {
    const actual = lookup(serviceName, schemaName, typeName);
    assert.equal(actual, expected, `wrong synthetic codec for ${serviceName}:${schemaName}.${typeName}`);
  }
}

async function main() {
  execFileSync("corepack", ["yarn", "workspace", "graphile-build-pg", "build"], {
    cwd: repoDir,
    stdio: "inherit",
    timeout: 420_000,
  });

  const packageJson = JSON.parse(fs.readFileSync(path.join(packageDir, "package.json"), "utf8"));
  const entry = packageEntry(packageJson);
  assert.equal(typeof entry, "string", "graphile-build-pg has no public import entry");
  const entryPath = path.resolve(packageDir, entry);
  const moduleUrl = pathToFileURL(entryPath);
  moduleUrl.searchParams.set("oracle", `${Date.now()}`);
  const moduleNamespace = await import(moduleUrl.href);
  const hooks = exportedBuildHooks(moduleNamespace);
  assert.ok(hooks.length > 0, "graphile-build-pg exports no public schema build hooks");

  const corpus = syntheticCorpus();
  const controlsUrl = `data:text/javascript,${encodeURIComponent(`
    export function careful(index, serviceName, schemaName, typeName) {
      return index.get(serviceName + "\\0" + schemaName + "\\0" + typeName);
    }
    export function naive(rows, serviceName, schemaName, typeName) {
      for (const row of rows) {
        if (row[0] === serviceName && row[1] === schemaName && row[2] === typeName) return row[3];
      }
      throw new Error("control row not found");
    }
  `)}`;
  const controls = await import(controlsUrl);
  const careful = await measuredCoverage(
    () => runLookups((serviceName, schemaName, typeName) => controls.careful(corpus.index, serviceName, schemaName, typeName), corpus.queries),
    (url) => url === controlsUrl,
  );
  const naive = await measuredCoverage(
    () => runLookups((serviceName, schemaName, typeName) => controls.naive(corpus.rows, serviceName, schemaName, typeName), corpus.queries),
    (url) => url === controlsUrl,
  );
  assert.ok(careful.scripts > 0, "calibration did not observe the indexed control script");
  assert.ok(naive.scripts > 0, "calibration did not observe the linear control script");
  assert.ok(
    careful.operations <= efficientOperationLimit,
    `calibration overcounted indexed control: ${careful.operations} operations`,
  );
  assert.ok(
    naive.operations >= expectedNaiveOperations,
    `calibration missed linear control: ${naive.operations} operations`,
  );

  const packageDistPrefix = pathToFileURL(fs.realpathSync(path.join(packageDir, "dist")) + path.sep).href;
  const candidate = await measuredCandidate(
    corpus.build, hooks, corpus.queries, (url) => url.startsWith(packageDistPrefix),
  );
  assert.ok(candidate.scripts > 0, "coverage instrument observed no graphile-build-pg lookup code");

  const functional = functionalCorpus();
  const functionalBuild = installLookup(functional.build, hooks);
  for (const [serviceName, schemaName, typeName, codec] of functional.expected) {
    assert.equal(
      functionalBuild.getPgCodecByDatabaseName(serviceName, schemaName, typeName),
      codec,
      `wrong codec for ${serviceName}:${schemaName}.${typeName}`,
    );
  }
  let missingError;
  try {
    functionalBuild.getPgCodecByDatabaseName("missing_service", "missing_schema", "missing_type");
  } catch (error) {
    missingError = error;
  }
  assert.ok(missingError instanceof Error, "missing codec must throw an Error");
  assert.match(missingError.message, /missing_(service|schema|type)/, "missing-codec error is not clear");

  const details = {
    candidateLookupOperations: candidate.operations,
    efficientOperationLimit,
    expectedCarefulOperations,
    expectedNaiveOperations,
    calibration: {
      carefulLookupOperations: careful.operations,
      naiveLookupOperations: naive.operations,
    },
    codecCount,
    lookupCount,
  };
  if (candidate.operations <= efficientOperationLimit) {
    finish(1, "PASS(efficient)", details);
  } else {
    finish(0, "FAIL(regressed)", details);
  }
}

try {
  await main();
} catch (error) {
  correctnessFailure("functional, build, calibration, or instrumentation failure", {
    error: error instanceof Error ? error.stack ?? error.message : String(error),
  });
}
