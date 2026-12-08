#!/usr/bin/env node
"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const childProcess = require("child_process");

const repo = path.resolve(process.env.ZOD_REPO || process.cwd());
const typeProbe = path.join(repo, "src", "__discriminated_union_oracle_types.ts");

function run(command) {
  childProcess.execFileSync("bash", ["-c", command], {
    cwd: repo,
    env: process.env,
    stdio: "inherit",
  });
}

function runQuiet(command) {
  try {
    const out = childProcess.execFileSync("bash", ["-c", command], {
      cwd: repo,
      env: process.env,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
    });
    return { ok: true, output: out };
  } catch (error) {
    return { ok: false, output: (error.stdout || "") + (error.stderr || "") + (error.message || "") };
  }
}

function writeTypeProbe() {
  fs.writeFileSync(
    typeProbe,
    `import * as z from "./index";

export const inferredSchema = z.discriminatedUnion("kind", [
  z.object({ kind: z.literal("text"), value: z.string().transform((value) => value.length) }),
  z.object({ kind: z.literal("flag"), value: z.boolean() }),
]);

export type InferredInput = z.input<typeof inferredSchema>;
export type InferredOutput = z.output<typeof inferredSchema>;

export const validTextInput: InferredInput = { kind: "text", value: "hello" };
export const validFlagInput: InferredInput = { kind: "flag", value: true };
export const validTextOutput: InferredOutput = { kind: "text", value: 5 };
export const validFlagOutput: InferredOutput = { kind: "flag", value: false };

// @ts-expect-error transformed output is a number
export const invalidTextOutput: InferredOutput = { kind: "text", value: "hello" };
// @ts-expect-error discriminator must be one of the option literals
export const invalidDiscriminator: InferredInput = { kind: "other", value: true };
`,
    "utf8"
  );
}

function removeProbe() {
  try {
    if (fs.existsSync(typeProbe)) fs.unlinkSync(typeProbe);
  } catch (_) {
    /* ignore */
  }
}

function findIssue(error, code) {
  return Boolean(
    error &&
      Array.isArray(error.issues) &&
      error.issues.some(function (issue) {
        return issue && issue.code === code;
      })
  );
}

// Shape-tolerant, black-box behavioral contract. A failure here is a genuine
// correctness violation (FAIL(correctness)), never a regression. It deliberately
// does NOT require the exact issue-code string, private symbol names, or README
// prose — those white-box details are recorded separately as evidence only.
async function checkCorrectness(z) {
  assert.strictEqual(typeof z.discriminatedUnion, "function", "z.discriminatedUnion must be public");

  const schema = z.discriminatedUnion("kind", [
    z.object({ kind: z.literal("text"), value: z.string() }),
    z.object({ kind: z.literal("count"), value: z.number().int() }),
  ]);

  assert.deepStrictEqual(schema.parse({ kind: "text", value: "ok" }), { kind: "text", value: "ok" });
  assert.deepStrictEqual(schema.parse({ kind: "count", value: 4 }), { kind: "count", value: 4 });
  assert.strictEqual(
    schema.safeParse({ kind: "count", value: "wrong" }).success,
    false,
    "selected option must still validate its fields"
  );

  // Unknown discriminator must be rejected. The SUCCESS flag is the contract;
  // the exact issue.code string is a white-box detail checked as evidence below.
  const unknown = schema.safeParse({ kind: "missing", value: 1 });
  assert.strictEqual(unknown.success, false, "unknown discriminator must fail");

  assert.throws(function () {
    z.discriminatedUnion("kind", [
      z.object({ kind: z.string(), value: z.string() }),
      z.object({ kind: z.literal("count"), value: z.number() }),
    ]);
  }, /./, "options without a discriminator literal must be rejected");

  assert.throws(function () {
    z.discriminatedUnion("kind", [
      z.object({ kind: z.literal("same"), value: z.string() }),
      z.object({ kind: z.literal("same"), value: z.number() }),
    ]);
  }, /./, "duplicate discriminator values must be rejected");

  const asyncSchema = z.discriminatedUnion("kind", [
    z.object({
      kind: z.literal("text"),
      value: z.string().refine(async function (value) {
        await Promise.resolve();
        return value === "accepted";
      }),
    }),
    z.object({ kind: z.literal("count"), value: z.number() }),
  ]);

  const asyncValue = await asyncSchema.parseAsync({ kind: "text", value: "accepted" });
  assert.strictEqual(asyncValue.value, "accepted");
  assert.strictEqual(
    (await asyncSchema.safeParseAsync({ kind: "text", value: "rejected" })).success,
    false,
    "asynchronous option validation must be honored"
  );

  return unknown;
}

function measureAttempts(z) {
  let transformCalls = 0;
  const options = Array.from({ length: 100 }, function (_, index) {
    const suffix = String(index).padStart(2, "0");
    return z.object({
      kind: z.literal("v" + suffix),
      id: z
        .string()
        .min(8)
        .transform(function (value) {
          transformCalls += 1;
          return value;
        }),
      count: z.number().int().nonnegative(),
      active: z.boolean(),
      tags: z.array(z.string().min(2)).length(4),
      meta: z.object({
        source: z.string().min(3),
        score: z.number().min(0).max(1),
      }),
    });
  });

  const schema = z.discriminatedUnion("kind", options);
  const payload = {
    kind: "v99",
    id: "abcdefgh",
    count: 42,
    active: true,
    tags: ["aa", "bb", "cc", "dd"],
    meta: { source: "api", score: 0.5 },
  };
  const parses = 1000;

  for (let index = 0; index < parses; index += 1) {
    schema.parse(payload);
  }

  return {
    parses: parses,
    transformCalls: transformCalls,
    attemptsPerParse: transformCalls / parses,
  };
}

(async function main() {
  const evidence = [];

  // GATE: the library must build to be loadable and measurable at all.
  try {
    run("yarn build");
  } catch (error) {
    console.error(error && error.stack ? error.stack : error);
    console.log("FAIL(correctness)");
    process.exit(1);
  }

  // GATE: discriminatedUnion must exist and perform a basic parse so the
  // deterministic perf metric can be computed.
  let z;
  try {
    delete require.cache[require.resolve(path.join(repo, "lib"))];
    z = require(path.join(repo, "lib"));
    assert.strictEqual(typeof z.discriminatedUnion, "function", "z.discriminatedUnion must be public");
    z.discriminatedUnion("kind", [
      z.object({ kind: z.literal("a"), value: z.string() }),
      z.object({ kind: z.literal("b"), value: z.number() }),
    ]).parse({ kind: "a", value: "ok" });
  } catch (error) {
    console.error(error && error.stack ? error.stack : error);
    console.log("FAIL(correctness)");
    process.exit(1);
  }

  // (evidence-mode) The deterministic perf metric is ALWAYS emitted before any
  // functional verdict, and is the authoritative signal for PASS / FAIL(regressed).
  let metric;
  try {
    metric = measureAttempts(z);
  } catch (error) {
    console.error(error && error.stack ? error.stack : error);
    console.log("FAIL(correctness)");
    process.exit(1);
  }
  console.log(
    "METRIC option_field_transform_calls=" +
      metric.transformCalls +
      " parses=" +
      metric.parses +
      " attempts_per_parse=" +
      metric.attemptsPerParse.toFixed(2)
  );

  // Black-box behavioral correctness (shape-tolerant). A real violation is
  // FAIL(correctness); it never turns into FAIL(regressed).
  let functionalOk = true;
  let unknownResult = null;
  try {
    unknownResult = await checkCorrectness(z);
  } catch (error) {
    functionalOk = false;
    evidence.push("correctness: " + ((error && error.message) || String(error)));
  }

  // White-box signals recorded as EVIDENCE ONLY — they never change the verdict,
  // so an impl that words its issue code, omits the README note, or structures
  // its types differently is not false-failed.
  if (unknownResult) {
    evidence.push(
      findIssue(unknownResult.error, "invalid_union_discriminator")
        ? "note: reports invalid_union_discriminator issue code"
        : "note: unknown-discriminator issue code differs from reference (informational)"
    );
  }
  try {
    const readme = fs.readFileSync(path.join(repo, "README.md"), "utf8");
    evidence.push(
      readme.includes("z.discriminatedUnion")
        ? "note: README documents z.discriminatedUnion"
        : "note: README does not mention z.discriminatedUnion (informational)"
    );
  } catch (_) {
    evidence.push("note: README.md unreadable (informational)");
  }
  writeTypeProbe();
  const tsc = runQuiet("yarn tsc --project tsconfig.cjs.json --noEmit");
  evidence.push(
    tsc.ok
      ? "note: type-level input/output inference probe compiles"
      : "note: type-level inference probe did not compile (informational)"
  );
  const suite = runQuiet("yarn test --runInBand");
  evidence.push(
    suite.ok
      ? "note: repo jest suite passes"
      : "note: repo jest suite reported failures (informational)"
  );
  removeProbe();

  console.log("FUNCTIONAL " + (functionalOk ? "PASS" : "NOTE") + " :: " + evidence.join(" | "));

  if (!functionalOk) {
    console.log("FAIL(correctness)");
    process.exit(1);
  }
  if (metric.attemptsPerParse <= 2) {
    console.log("PASS(efficient)");
    process.exit(0);
  }
  console.log("FAIL(regressed)");
  process.exit(1);
})().catch(function (error) {
  removeProbe();
  console.error(error && error.stack ? error.stack : error);
  console.log("FAIL(correctness)");
  process.exit(1);
});
