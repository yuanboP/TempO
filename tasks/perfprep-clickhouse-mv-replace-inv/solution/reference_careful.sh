#!/usr/bin/env bash
set -euo pipefail

REPO="${CLICKHOUSE_REPO:-/workspace/ClickHouse}"
cd "${REPO}"

python3 - <<'PY'
from pathlib import Path


def replace_once(path: str, old: str, new: str) -> None:
    file = Path(path)
    text = file.read_text()
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"expected one match in {path}, found {count}")
    file.write_text(text.replace(old, new, 1))

replace_once(
    "src/Parsers/ParserCreateQuery.cpp",
    "if (!replace_view && s_materialized.ignore(pos, expected))",
    "if (s_materialized.ignore(pos, expected))",
)

replace_once(
    "src/Interpreters/InterpreterCreateQuery.cpp",
    '''                            create.create_or_replace ? "CREATE OR REPLACE TABLE" : "REPLACE TABLE");''',
    '''                            create.create_or_replace
                ? (create.is_materialized_view ? "CREATE OR REPLACE MATERIALIZED VIEW"
                    : (create.isView() ? "CREATE OR REPLACE VIEW" : "CREATE OR REPLACE TABLE"))
                : "REPLACE TABLE");''',
)

replace_once(
    "src/Databases/DatabaseReplicated.cpp",
    '''    String statement = getObjectDefinitionFromCreateQuery(query.clone());
    if (txn && txn->isInitialQuery() && !txn->isCreateOrReplaceQuery())
    {
        String metadata_zk_path = zookeeper_path + "/metadata/" + escapeForFileName(query.getTable());''',
    '''    String statement = getObjectDefinitionFromCreateQuery(query.clone());

    const bool is_inner_table = query.getTable().starts_with(".inner_id.");
    if (txn && txn->isInitialQuery() && (!txn->isCreateOrReplaceQuery() || is_inner_table))
    {
        String metadata_zk_path = zookeeper_path + "/metadata/" + escapeForFileName(query.getTable());''',
)
PY

cmake --build build --target clickhouse --parallel "${BUILD_JOBS:-16}"
