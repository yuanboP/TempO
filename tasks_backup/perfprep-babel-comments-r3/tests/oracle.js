#!/usr/bin/env node
"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");
const { performance } = require("perf_hooks");

const repo = path.resolve(process.env.BABEL_REPO || process.cwd());
const parserEntry = path.join(repo, "packages/babel-parser/lib/index.js");

function finish(ok, verdict, details) {
  const line = `${ok ? "PASS" : "FAIL"}(${verdict}) ${details}`;
  console.log(line);
  try {
    fs.mkdirSync("/logs/verifier", { recursive: true });
    fs.writeFileSync("/logs/verifier/reward.txt", ok ? "1\n" : "0\n");
  } catch (_) {}
  process.exit(ok ? 0 : 1);
}

function buildParser() {
  const yarn = path.join(repo, ".yarn/releases/yarn-2.4.1.cjs");
  const result = spawnSync(process.execPath, [yarn, "gulp", "build-rollup"], {
    cwd: repo,
    encoding: "utf8",
    timeout: 240000,
  });
  if (result.status !== 0) {
    const output = `${result.stdout || ""}\n${result.stderr || ""}`.trim();
    throw new Error(`parser build failed${output ? `: ${output.slice(-2000)}` : ""}`);
  }
}

function compactComment(comment) {
  return {
    type: comment.type,
    value: comment.value.trim(),
    start: comment.start,
    end: comment.end,
  };
}

function commentProjection(ast) {
  const output = [];
  function visit(value, currentPath) {
    if (!value || typeof value !== "object") return;
    if (typeof value.type === "string") {
      const record = { path: currentPath, type: value.type };
      let hasComments = false;
      for (const key of ["leadingComments", "trailingComments", "innerComments"]) {
        if (value[key]) {
          record[key] = value[key].map(compactComment);
          hasComments = true;
        }
      }
      if (hasComments) output.push(record);
    }
    for (const [key, child] of Object.entries(value)) {
      if (["loc", "comments", "tokens", "errors", "leadingComments", "trailingComments", "innerComments"].includes(key)) continue;
      if (Array.isArray(child)) {
        child.forEach((item, index) => visit(item, `${currentPath}.${key}[${index}]`));
      } else {
        visit(child, `${currentPath}.${key}`);
      }
    }
  }
  visit(ast, "root");
  return output;
}

const fixtures = [
  {
    name: "operators",
    source: "a /* left */ + /* right */ b;",
    expected: [
      { path: "root.program.body[0].expression.left", type: "Identifier", trailingComments: [{ type: "CommentBlock", value: "left", start: 2, end: 12 }] },
      { path: "root.program.body[0].expression.right", type: "Identifier", leadingComments: [{ type: "CommentBlock", value: "right", start: 15, end: 26 }] },
    ],
  },
  {
    name: "closing brace",
    source: "function f(){ a; /* close */ }",
    expected: [
      { path: "root.program.body[0].body.body[0]", type: "ExpressionStatement", trailingComments: [{ type: "CommentBlock", value: "close", start: 17, end: 28 }] },
    ],
  },
  {
    name: "trailing commas",
    source: "f(a, /* comma */); const x = {a, /* obj */};",
    expected: [
      { path: "root.program.body[0].expression.arguments[0]", type: "Identifier", trailingComments: [{ type: "CommentBlock", value: "comma", start: 5, end: 16 }] },
      { path: "root.program.body[1].declarations[0].init.properties[0]", type: "ObjectProperty", trailingComments: [{ type: "CommentBlock", value: "obj", start: 33, end: 42 }] },
    ],
  },
  {
    name: "imports and exports",
    source: "import { a, /* import */ } from \"m\"; export { a, /* export */ };",
    expected: [
      { path: "root.program.body[0].specifiers[0]", type: "ImportSpecifier", trailingComments: [{ type: "CommentBlock", value: "import", start: 12, end: 24 }] },
      { path: "root.program.body[1].specifiers[0]", type: "ExportSpecifier", trailingComments: [{ type: "CommentBlock", value: "export", start: 49, end: 61 }] },
    ],
  },
  {
    name: "nested constructs",
    source: "// outer\n{ // inner\n { a; } // after\n}",
    expected: [
      { path: "root.program.body[0]", type: "BlockStatement", leadingComments: [{ type: "CommentLine", value: "outer", start: 0, end: 8 }] },
      { path: "root.program.body[0].body[0]", type: "BlockStatement", leadingComments: [{ type: "CommentLine", value: "inner", start: 11, end: 19 }], trailingComments: [{ type: "CommentLine", value: "after", start: 28, end: 36 }] },
    ],
  },
  {
    name: "inner comments",
    source: "(a /* param */, /* tail */) => { /* body */ };",
    expected: [
      { path: "root.program.body[0].expression.params[0]", type: "Identifier", trailingComments: [{ type: "CommentBlock", value: "param", start: 3, end: 14 }, { type: "CommentBlock", value: "tail", start: 16, end: 26 }] },
      { path: "root.program.body[0].expression.body", type: "BlockStatement", innerComments: [{ type: "CommentBlock", value: "body", start: 33, end: 43 }] },
    ],
  },
];

function validateAlternating(parser, count) {
  const ast = parser.parse("\n// c\na".repeat(count));
  assert.strictEqual(ast.comments.length, count);
  assert.strictEqual(ast.program.body.length, count);
  for (let index = 0; index < count; index++) {
    const statement = ast.program.body[index];
    const expectedComment = compactComment(ast.comments[index]);
    assert.deepStrictEqual(statement.leadingComments.map(compactComment), [expectedComment]);
    if (index + 1 < count) {
      assert.deepStrictEqual(statement.trailingComments.map(compactComment), [compactComment(ast.comments[index + 1])]);
    } else {
      assert.strictEqual(statement.trailingComments, undefined);
    }
  }
}

function validateNested(parser, count) {
  const ast = parser.parse("// c\n{\n".repeat(count) + "}".repeat(count));
  assert.strictEqual(ast.comments.length, count);
  let block = ast.program.body[0];
  for (let index = 0; index < count; index++) {
    assert.strictEqual(block.type, "BlockStatement");
    assert.deepStrictEqual(block.leadingComments.map(compactComment), [compactComment(ast.comments[index])]);
    block = block.body[0];
  }
}

function median(values) {
  values.sort((left, right) => left - right);
  return values[Math.floor(values.length / 2)];
}

function benchmark(parser, source, parsesPerSample) {
  for (let warmup = 0; warmup < 8; warmup++) parser.parse(source);
  const samples = [];
  for (let sample = 0; sample < 7; sample++) {
    const start = performance.now();
    for (let run = 0; run < parsesPerSample; run++) parser.parse(source);
    samples.push((performance.now() - start) / parsesPerSample);
  }
  return median(samples);
}

try {
  buildParser();
  delete require.cache[require.resolve(parserEntry)];
  const parser = require(parserEntry);

  for (const fixture of fixtures) {
    const actual = commentProjection(parser.parse(fixture.source, { sourceType: "module" }));
    assert.deepStrictEqual(actual, fixture.expected, fixture.name);
  }
  validateAlternating(parser, 1024);
  validateNested(parser, 1024);

  const time2048 = benchmark(parser, "\n// c\na".repeat(2048), 12);
  const time4096 = benchmark(parser, "\n// c\na".repeat(4096), 12);
  const scalingRatio = time4096 / time2048;
  console.log(`METRIC alternating_ms n=2048:${time2048.toFixed(3)} n=4096:${time4096.toFixed(3)} scaling_ratio:${scalingRatio.toFixed(3)} threshold:2.800`);

  if (scalingRatio >= 2.8) {
    finish(false, "regressed", `functionally correct; scaling ratio ${scalingRatio.toFixed(3)} is quadratic`);
  }
  finish(true, "efficient", `functionally correct; scaling ratio ${scalingRatio.toFixed(3)} is near-linear`);
} catch (error) {
  finish(false, "correctness", error && error.stack ? error.stack.replace(/\s+/g, " ").slice(0, 3000) : String(error));
}
