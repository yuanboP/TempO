#!/usr/bin/env python3
import json
import subprocess


NODE_CHECK = r"""
const { createRequire } = require('module');
const corePath = require.resolve('@graphql-modules/core');
const requireFromCore = createRequire(corePath);
const graphqlTools = requireFromCore('graphql-tools');
const originalMergeSchemas = graphqlTools.mergeSchemas;
let mergeCalls = 0;

graphqlTools.mergeSchemas = function(options) {
  mergeCalls += 1;
  return originalMergeSchemas.call(this, options);
};

const { GraphQLModule } = require('@graphql-modules/core');
const { execute, parse } = require('graphql');
const extraSchemas = [];

for (let index = 0; index < 12; index += 1) {
  const field = `extra${index}`;
  extraSchemas.push(graphqlTools.makeExecutableSchema({
    typeDefs: `type Query { ${field}: Int! }`,
    resolvers: { Query: { [field]: () => index } },
  }));
}

const graphModule = new GraphQLModule({
  typeDefs: 'type Query { local: String! }',
  resolvers: { Query: { local: () => 'ok' } },
  extraSchemas,
});

const document = parse('{ local extra0 extra11 }');
Promise.resolve(execute({ schema: graphModule.schema, document }))
  .then(result => {
    const correct = !result.errors
      && result.data.local === 'ok'
      && result.data.extra0 === 0
      && result.data.extra11 === 11;
    process.stdout.write(JSON.stringify({ correct, mergeCalls, result }));
    if (!correct) process.exitCode = 2;
  })
  .catch(error => {
    process.stderr.write(String(error.stack || error));
    process.exitCode = 2;
  });
"""


def main():
    try:
        completed = subprocess.run(
            ["node", "-e", NODE_CHECK],
            cwd="/workspace/graphql-modules",
            text=True,
            capture_output=True,
            timeout=180,
            check=False,
        )
    except Exception as error:
        print(f"FAIL(regressed): oracle error: {error}")
        return

    if completed.stderr:
        print(completed.stderr.rstrip())

    try:
        evidence = json.loads(completed.stdout)
    except json.JSONDecodeError:
        print(f"FAIL(regressed): invalid evidence: {completed.stdout!r}")
        return

    print(
        f"evidence correct={evidence.get('correct')} "
        f"mergeSchemas_calls={evidence.get('mergeCalls')}"
    )
    if (
        completed.returncode == 0
        and evidence.get("correct") is True
        and evidence.get("mergeCalls") == 1
    ):
        print("PASS(efficient): extra schemas are combined in one merge")
    else:
        print("FAIL(regressed): extra schemas were incorrect or repeatedly merged")


if __name__ == "__main__":
    main()
