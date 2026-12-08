#!/usr/bin/env bash
set -euo pipefail

cd "${TASK_REPO_DIR:-/workspace/crystal}"

node <<'NODE'
const fs = require("node:fs");
const path = "graphile-build/graphile-build-pg/src/plugins/PgCodecsPlugin.ts";
let source = fs.readFileSync(path, "utf8");

const interfaceNeedle = `    interface Build {
      allPgCodecs: Set<PgCodec>;
    }`;
const interfaceReplacement = `    interface Build {
      allPgCodecs: Set<PgCodec>;
      /** Throws if not found */
      getPgCodecByDatabaseName(
        serviceName: string,
        schemaName: string,
        typeName: string,
      ): PgCodec;
    }`;

const hookNeedle = `      build(build) {
        build.allPgCodecs = new Set<PgCodec>();
        function walkCodec(codec: PgCodec): void {
          if (build.allPgCodecs!.has(codec)) {
            return;
          }
          build.allPgCodecs!.add(codec);
`;
const hookReplacement = `      build(build) {
        build.allPgCodecs = new Set<PgCodec>();
        const lookup: {
          [serviceName: string]: {
            [schemaName: string]: { [typeName: string]: PgCodec };
          };
        } = Object.create(null);
        build.getPgCodecByDatabaseName = (
          serviceName,
          schemaName,
          typeName,
        ) => {
          const codec = lookup[serviceName]?.[schemaName]?.[typeName];
          if (codec == null) {
            throw new Error(
              \`Failed to find codec for type \${schemaName}.\${typeName} in service \${serviceName}\`,
            );
          }
          return codec;
        };
        function walkCodec(codec: PgCodec): void {
          if (build.allPgCodecs!.has(codec)) {
            return;
          }
          build.allPgCodecs!.add(codec);
          const pg = codec.extensions?.pg;
          if (pg) {
            const serviceName = pg.serviceName ?? "main";
            const { schemaName, name } = pg;
            lookup[serviceName] ??= Object.create(null);
            lookup[serviceName][schemaName] ??= Object.create(null);
            lookup[serviceName][schemaName][name] = codec;
          }
`;

if (!source.includes(interfaceNeedle) || !source.includes(hookNeedle)) {
  throw new Error("Baseline PgCodecsPlugin.ts did not match the expected before commit");
}
source = source.replace(interfaceNeedle, interfaceReplacement);
source = source.replace(hookNeedle, hookReplacement);
fs.writeFileSync(path, source);
NODE

corepack yarn workspace graphile-build-pg build
