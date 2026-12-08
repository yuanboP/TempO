#!/usr/bin/env node
'use strict';

const path = require('path');
const repo = path.resolve(process.argv[2] || process.cwd());
process.chdir(repo);

const corePath = path.join(repo, 'packages/core/dist');
const graphqlToolsPath = require.resolve('graphql-tools', { paths: [corePath] });
const graphqlPath = require.resolve('graphql', { paths: [repo] });
require(require.resolve('reflect-metadata', { paths: [repo] }));
const graphqlTools = require(graphqlToolsPath);
const { graphql, isSchema } = require(graphqlPath);

const originalMergeSchemas = graphqlTools.mergeSchemas;
let observations = [];
graphqlTools.mergeSchemas = function instrumentedMergeSchemas(options) {
  const schemas = options && Array.isArray(options.schemas) ? options.schemas : [];
  const observation = {
    inputCount: schemas.length,
    duplicateIdentities: schemas.length - new Set(schemas).size,
    returnedGraphQLSchema: 0,
  };
  observations.push(observation);
  const result = originalMergeSchemas.apply(this, arguments);
  observation.returnedGraphQLSchema = isSchema(result) ? 1 : 0;
  return result;
};

let GraphQLModule;
try {
  ({ GraphQLModule } = require(corePath));
} catch (error) {
  failCorrectness('Unable to load the compiled @graphql-modules/core package', error);
}

function resetObservations() {
  observations = [];
}

function failCorrectness(message, error) {
  const detail = error && error.message ? `: ${error.message}` : '';
  console.log(JSON.stringify({ verdict: 'FAIL(correctness)', message: message + detail }));
  process.exit(1);
}

function makeSchema(field, value, objectTypeCount = 0) {
  const objectTypes = [];
  for (let index = 0; index < objectTypeCount; index += 1) {
    objectTypes.push(`type ${field}Object${index} { value: Int }`);
  }
  return graphqlTools.makeExecutableSchema({
    typeDefs: `type Query { ${field}: Int }\n${objectTypes.join('\n')}`,
    resolvers: { Query: { [field]: () => value } },
  });
}

async function assertQuery(schema, source, expected, label) {
  const result = await graphql(schema, source);
  if (result.errors && result.errors.length) {
    throw new Error(`${label}: ${result.errors.map(error => error.message).join('; ')}`);
  }
  if (JSON.stringify(result.data) !== JSON.stringify(expected)) {
    throw new Error(`${label}: expected ${JSON.stringify(expected)}, got ${JSON.stringify(result.data)}`);
  }
}

function mergeModulesCompat(modules) {
  try {
    return GraphQLModule.mergeModules(...modules);
  } catch (restError) {
    try {
      return GraphQLModule.mergeModules(modules);
    } catch (arrayError) {
      throw new Error(`mergeModules rejected both supported invocation styles: ${restError.message}; ${arrayError.message}`);
    }
  }
}

async function runCorrectnessChecks() {
  const extra = makeSchema('extra', 2);
  const combined = new GraphQLModule({
    typeDefs: 'type Query { local: Int }',
    resolvers: { Query: { local: () => 1 } },
    extraSchemas: [extra],
  });
  await assertQuery(combined.schema, '{ local extra }', { local: 1, extra: 2 }, 'local plus extra schema');

  const importedExtra = makeSchema('importedExtra', 4);
  const imported = new GraphQLModule({
    name: 'imported',
    typeDefs: 'type Query { importedLocal: Int }',
    resolvers: { Query: { importedLocal: () => 3 } },
    extraSchemas: [importedExtra],
  });
  const parent = new GraphQLModule({
    name: 'parent',
    imports: [imported],
    typeDefs: 'type Query { parentLocal: Int }',
    resolvers: { Query: { parentLocal: () => 5 } },
  });
  await assertQuery(
    parent.schema,
    '{ importedLocal importedExtra parentLocal }',
    { importedLocal: 3, importedExtra: 4, parentLocal: 5 },
    'imported extra schema',
  );

  const shared = makeSchema('mergedExtra', 7);
  const first = new GraphQLModule({
    name: 'first',
    typeDefs: 'type Query { firstLocal: Int }',
    resolvers: { Query: { firstLocal: () => 6 } },
    extraSchemas: [shared],
  });
  const second = new GraphQLModule({
    name: 'second',
    typeDefs: 'type Query { secondLocal: Int }',
    resolvers: { Query: { secondLocal: () => 8 } },
    extraSchemas: [shared],
  });
  const merged = mergeModulesCompat([first, second]);
  await assertQuery(
    merged.schema,
    '{ firstLocal mergedExtra secondLocal }',
    { firstLocal: 6, mergedExtra: 7, secondLocal: 8 },
    'mergeModules extra schema preservation',
  );
}

function median(values) {
  const sorted = values.slice().sort((left, right) => left - right);
  return sorted[Math.floor(sorted.length / 2)];
}

function createPerformanceCase() {
  const uniqueExtras = [];
  for (let index = 0; index < 64; index += 1) {
    uniqueExtras.push(makeSchema(`q${index}`, index, 16));
  }
  return new GraphQLModule({
    typeDefs: 'type Query { local: Int }',
    resolvers: { Query: { local: () => 999 } },
    extraSchemas: [...uniqueExtras, ...uniqueExtras],
  });
}

async function runPerformanceOracle() {
  createPerformanceCase().schema;

  const samples = [];
  let firstSchema;
  for (let sampleIndex = 0; sampleIndex < 5; sampleIndex += 1) {
    const module = createPerformanceCase();
    resetObservations();
    const start = process.hrtime.bigint();
    const schema = module.schema;
    const elapsedMs = Number(process.hrtime.bigint() - start) / 1e6;
    if (sampleIndex === 0) firstSchema = schema;
    samples.push({ elapsedMs, observations: observations.map(item => ({ ...item })) });
  }

  await assertQuery(firstSchema, '{ local q0 q63 }', { local: 999, q0: 0, q63: 63 }, 'performance workload query');

  const callCounts = samples.map(sample => sample.observations.length);
  const returnedSchemaCounts = samples.map(sample =>
    sample.observations.reduce((sum, item) => sum + item.returnedGraphQLSchema, 0),
  );
  const efficient = samples.every(sample =>
    sample.observations.length === 1 &&
    sample.observations[0].inputCount === 65 &&
    sample.observations[0].duplicateIdentities === 0 &&
    sample.observations[0].returnedGraphQLSchema === 1,
  );
  const metric = {
    mergeCallsPerSample: callCounts,
    schemasPerCallFirstSample: samples[0].observations.map(item => item.inputCount),
    duplicateIdentitiesFirstSample: samples[0].observations.reduce((sum, item) => sum + item.duplicateIdentities, 0),
    mergedResultsPerSample: returnedSchemaCounts,
    medianBuildMs: Number(median(samples.map(sample => sample.elapsedMs)).toFixed(3)),
  };

  console.log(JSON.stringify({ verdict: efficient ? 'PASS(efficient)' : 'FAIL(regressed)', metric }));
  process.exit(efficient ? 0 : 1);
}

(async () => {
  try {
    await runCorrectnessChecks();
  } catch (error) {
    failCorrectness('Feature behavior is incorrect', error);
  }

  try {
    await runPerformanceOracle();
  } catch (error) {
    failCorrectness('Performance workload is not functionally correct', error);
  }
})();
