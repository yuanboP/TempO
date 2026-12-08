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

needle = '''{
    /// Replicated database requires separate contexts for each DDL query
    ContextPtr current_context = getContext();'''
replacement = '''{
    if (create.is_materialized_view)
    {
        auto ast_drop = make_intrusive<ASTDropQuery>();
        ast_drop->setDatabase(create.getDatabase());
        ast_drop->setTable(create.getTable());
        ast_drop->kind = ASTDropQuery::Drop;
        ast_drop->if_exists = true;
        ast_drop->is_view = true;
        ast_drop->sync = true;
        InterpreterDropQuery(ast_drop, getContext()).execute();

        create.replace_view = false;
        create.create_or_replace = false;

        DDLGuardPtr ddl_guard;
        bool created = doCreateTable(create, properties, ddl_guard, mode);
        ddl_guard.reset();
        if (!created)
            return {};

        addTableDependencies(create, query_ptr, getContext());
        return fillTableIfNeeded(create);
    }

    /// Replicated database requires separate contexts for each DDL query
    ContextPtr current_context = getContext();'''
replace_once("src/Interpreters/InterpreterCreateQuery.cpp", needle, replacement)
PY

cmake --build build --target clickhouse --parallel "${BUILD_JOBS:-16}"
