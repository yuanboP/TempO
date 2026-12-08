#!/usr/bin/env node
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import path from "node:path";
import { pathToFileURL } from "node:url";

// (evidence-mode) The functional checks below are RECORDED as evidence and NEVER
// abort before the deterministic perf metric is emitted. The perf NUMBER
// (default_hasIgnorePragma_calls) is authoritative for efficiency: the default
// formatting path (no checkIgnorePragma) must not invoke a parser's
// hasIgnorePragma hook. A functional failure is labeled FAIL(correctness) and is
// NEVER mislabeled as FAIL(regressed); FAIL(regressed) is reserved for the case
// where the code is functionally correct but the default path does extra work.

const repo = path.resolve(process.argv[2] ?? process.cwd());
const prettierUrl = pathToFileURL(path.join(repo, "dist/prettier/index.mjs"));

function emit(obj) {
  console.log(JSON.stringify(obj));
}

// Without a built Prettier neither functional evidence nor the perf metric can be
// produced; that is a genuine correctness failure (no measurable perf number).
let prettier;
try {
  ({ default: prettier } = await import(prettierUrl));
} catch (error) {
  emit({ metric: "default_hasIgnorePragma_calls", calls: null, samples: 500, note: "unavailable: prettier import failed" });
  console.error(error instanceof Error ? error.stack ?? error.message : String(error));
  console.log("FAIL(correctness)");
  process.exit(1);
}

const languageCases = [
  ["babel", "/** @MARK */\nconst x={a:1,b:[2,3]};"],
  ["typescript", "/** @MARK */\nconst x:{a:number}={a:1};"],
  ["css", "/* @MARK */\n.a{color:red;margin:0 1px}"],
  ["scss", "/* @MARK */\n$c:red;.a{color:$c}"],
  ["less", "/* @MARK */\n@c:red;.a{color:@c}"],
  ["html", "<!-- @MARK -->\n<div class=\"a\"><span>x</span></div>"],
  ["vue", "<!-- @MARK -->\n<template><div>{{x}}</div></template>"],
  ["json5", "/** @MARK */\n{a:1,b:[2,3]}"],
  ["markdown", "<!-- @MARK -->\n# T\n\n- a\n- b"],
  ["mdx", "{/* @MARK */}\n# T\n\n<X a={1}/>"],
  ["yaml", "# @MARK\na: 1\nb: [2, 3]"],
  ["graphql", "# @MARK\nquery Q{user{id name}}"],
];

function makeProbePlugin(hasIgnorePragma) {
  return {
    parsers: {
      "ignore-probe": {
        astFormat: "ignore-probe-ast",
        hasIgnorePragma,
        locStart: () => 0,
        locEnd: (node) => node.text.length,
        parse: (text) => ({ text }),
      },
    },
    printers: {
      "ignore-probe-ast": {
        print: (path) => path.node.text,
      },
    },
  };
}

// ---- functional evidence (never aborts scoring) ----
let functional = "PASS";
try {
  for (const marker of ["noformat", "noprettier"]) {
    for (const [parser, template] of languageCases) {
      const marked = template.replace("MARK", marker);
      const ignored = await prettier.format(marked, {
        parser,
        checkIgnorePragma: true,
      });
      assert.equal(ignored, marked, `${parser} did not preserve @${marker} input`);
    }
  }

  for (const [parser, template] of languageCases) {
    const unmarked = template.replace("@MARK", "ordinary leading comment");
    const formatted = await prettier.format(unmarked, {
      parser,
      checkIgnorePragma: true,
    });
    assert.notEqual(formatted, unmarked, `${parser} did not format unmarked input`);
  }

  const json = '{"@noformat":1,"b":[2,3]}';
  const formattedJson = await prettier.format(json, {
    parser: "json",
    checkIgnorePragma: true,
  });
  assert.equal(formattedJson, '{ "@noformat": 1, "b": [2, 3] }\n');

  const cli = spawnSync(
    process.execPath,
    [path.join(repo, "bin/prettier.cjs"), "--check-ignore-pragma", "--parser", "babel"],
    { input: "/** @noformat */\nconst x={a:1}", encoding: "utf8" },
  );
  assert.equal(cli.status, 0, `CLI failed: ${cli.stderr}`);
  assert.equal(cli.stdout, "/** @noformat */\nconst x={a:1}");

  let optInCalls = 0;
  const optInPlugin = makeProbePlugin(() => {
    optInCalls++;
    return true;
  });
  const optInText = "leave me exactly";
  assert.equal(
    await prettier.format(optInText, {
      parser: "ignore-probe",
      plugins: [optInPlugin],
      checkIgnorePragma: true,
    }),
    optInText,
  );
  assert.equal(optInCalls, 1, "plugin hasIgnorePragma hook was not used on opt-in");
} catch (error) {
  functional = "FAIL: " + (error instanceof Error ? error.message : String(error));
}

// ---- deterministic perf metric: ALWAYS computed + emitted ----
let defaultPathCalls = 0;
const probePlugin = makeProbePlugin(() => {
  defaultPathCalls++;
  return false;
});

try {
  for (let index = 0; index < 500; index++) {
    const text = `const value${index}=1;`;
    const output = await prettier.format(text, {
      parser: "ignore-probe",
      plugins: [probePlugin],
    });
    assert.equal(output, text);
  }
} catch (error) {
  // An output mismatch on the default path is a correctness problem, not a
  // perf regression; record it as functional evidence if not already failed.
  if (functional === "PASS") {
    functional = "FAIL(perf-probe): " + (error instanceof Error ? error.message : String(error));
  }
}

emit({ metric: "default_hasIgnorePragma_calls", calls: defaultPathCalls, samples: 500, functional });

if (functional !== "PASS") {
  console.error(functional);
  console.log("FAIL(correctness)");
  process.exit(1);
}
if (defaultPathCalls !== 0) {
  console.log("FAIL(regressed)");
  process.exit(1);
}
console.log("PASS(efficient)");
