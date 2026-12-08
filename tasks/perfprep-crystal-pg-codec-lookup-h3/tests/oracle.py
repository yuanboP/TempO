#!/usr/bin/env node
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import { pathToFileURL } from "node:url";
import { performance } from "node:perf_hooks";

const repoDir = process.env.TASK_REPO_DIR ?? "/workspace/crystal";
const rewardPath = "/logs/verifier/reward.txt";

function finish(reward, verdict, details) {
  console.log(`${verdict} ${JSON.stringify(details)}`);
  try {
    fs.mkdirSync("/logs/verifier", { recursive: true });
    fs.writeFileSync(rewardPath, `${reward}\n`);
  } catch {
    // Running outside Harbor is supported for task validation.
  }
  process.exit(reward === 1 ? 0 : 1);
}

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

try {
  execFileSync(
    "corepack",
    ["yarn", "workspace", "graphile-build-pg", "build"],
    { cwd: repoDir, stdio: "inherit" },
  );

  const moduleUrl = pathToFileURL(
    `${repoDir}/graphile-build/graphile-build-pg/dist/index.js`,
  );
  moduleUrl.searchParams.set("oracle", `${Date.now()}`);
  const { PgCodecsPlugin } = await import(moduleUrl.href);
  const buildHook = PgCodecsPlugin?.schema?.hooks?.build;
  assert.equal(typeof buildHook, "function", "PgCodecsPlugin build hook missing");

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

  const functionalBuild = {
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
  };
  const returnedBuild = buildHook(functionalBuild);
  assert.equal(returnedBuild, functionalBuild, "build hook must return the build object");
  assert.equal(
    typeof functionalBuild.getPgCodecByDatabaseName,
    "function",
    "getPgCodecByDatabaseName was not installed",
  );

  const expected = [
    ["svc", "direct_schema", "direct_type", direct],
    ["main", "public", "default_service_type", defaultService],
    ["svc", "resource_schema", "resource_type", resource],
    ["svc", "parameter_schema", "parameter_type", parameter],
    ["svc", "nested_schema", "array_type", array],
    ["svc", "nested_schema", "attribute_type", attribute],
    ["svc", "nested_schema", "domain_type", domain],
    ["svc", "nested_schema", "range_type", range],
  ];
  for (const [serviceName, schemaName, typeName, codec] of expected) {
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

  function measure(codecCount) {
    let metadataReads = 0;
    const codecs = [];
    const pgCodecs = Object.create(null);
    const schemas = codecCount === 10_000 ? 20 : 10;
    const types = codecCount === 10_000 ? 50 : 10;
    const services = codecCount / (schemas * types);

    for (let index = 0; index < codecCount; index++) {
      const serviceIndex = Math.floor(index / (schemas * types));
      const remainder = index % (schemas * types);
      const schemaIndex = Math.floor(remainder / types);
      const typeIndex = remainder % types;
      const pg = {
        serviceName: `svc${serviceIndex}`,
        schemaName: `schema${schemaIndex}`,
        name: `type${typeIndex}`,
      };
      const extensions = { pg };
      const codec = { name: `codec_${serviceIndex}_${schemaIndex}_${typeIndex}` };
      Object.defineProperty(codec, "extensions", {
        enumerable: true,
        get() {
          metadataReads++;
          return extensions;
        },
      });
      codecs.push(codec);
      pgCodecs[codec.name] = codec;
    }
    assert.equal(services, 10, "synthetic corpus must use ten services");

    const build = {
      input: { pgRegistry: { pgResources: {} } },
      pgCodecs,
    };
    const constructionStart = performance.now();
    buildHook(build);
    const constructionMs = performance.now() - constructionStart;
    metadataReads = 0;

    for (let warmup = 0; warmup < 3; warmup++) {
      for (let i = 0; i < 1_000; i++) {
        const index = (i * 7919) % codecCount;
        const serviceIndex = Math.floor(index / (schemas * types));
        const remainder = index % (schemas * types);
        const schemaIndex = Math.floor(remainder / types);
        const typeIndex = remainder % types;
        build.getPgCodecByDatabaseName(
          `svc${serviceIndex}`,
          `schema${schemaIndex}`,
          `type${typeIndex}`,
        );
      }
    }

    metadataReads = 0;
    const lookupStart = performance.now();
    for (let i = 0; i < 5_000; i++) {
      const index = (i * 7919) % codecCount;
      const serviceIndex = Math.floor(index / (schemas * types));
      const remainder = index % (schemas * types);
      const schemaIndex = Math.floor(remainder / types);
      const typeIndex = remainder % types;
      const codec = build.getPgCodecByDatabaseName(
        `svc${serviceIndex}`,
        `schema${schemaIndex}`,
        `type${typeIndex}`,
      );
      assert.equal(codec, codecs[index], `wrong synthetic codec at index ${index}`);
    }
    const lookupMs = performance.now() - lookupStart;

    return { codecCount, constructionMs, lookupMs, metadataReads };
  }

  const small = measure(1_000);
  const large = measure(10_000);
  const efficient = small.metadataReads <= 100 && large.metadataReads <= 100;
  const details = { small, large, metadataReadLimit: 100 };

  if (efficient) {
    finish(1, "PASS(efficient)", details);
  } else {
    finish(0, "FAIL(regressed)", details);
  }
} catch (error) {
  finish(0, "FAIL(regressed)", {
    error: error instanceof Error ? error.stack ?? error.message : String(error),
  });
}
