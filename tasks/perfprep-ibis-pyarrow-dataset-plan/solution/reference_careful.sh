#!/usr/bin/env bash
set -euo pipefail
cd "${REPO_DIR:-/root/ibis}"
python - <<'PY'
from pathlib import Path

api = Path("ibis/expr/api.py")
text = api.read_text()
anchor = '''@_memtable.register("polars.LazyFrame")
def _memtable_from_polars_lazyframe(data: pl.LazyFrame, **kwargs):
'''
addition = '''@_memtable.register("pyarrow.dataset.Dataset")
def _memtable_from_pyarrow_dataset(
    data,
    *,
    name: str | None = None,
    schema: SchemaLike | None = None,
    columns: Iterable[str] | None = None,
):
    from ibis.formats.pyarrow import PyArrowDatasetProxy

    if columns is not None:
        assert schema is None, "if `columns` is not `None` then `schema` must be `None`"
        schema = sch.Schema(dict(zip(columns, sch.schema(data.schema).values())))
    return ops.InMemoryTable(
        name=name if name is not None else util.gen_name("pyarrow_dataset_memtable"),
        schema=sch.schema(data.schema) if schema is None else schema,
        data=PyArrowDatasetProxy(data),
    ).to_expr()


'''
if "def _memtable_from_pyarrow_dataset" not in text:
    if anchor not in text:
        raise RuntimeError("api.py insertion point not found")
    api.write_text(text.replace(anchor, addition + anchor))

pyarrow = Path("ibis/formats/pyarrow.py")
text = pyarrow.read_text()
if "import functools\n" not in text:
    text = text.replace(
        "from __future__ import annotations\n",
        "from __future__ import annotations\n\nimport functools\n",
    )
anchor = "class PyArrowTableProxy(TableProxy):\n"
addition = '''class PyArrowDatasetProxy(TableProxy):
    __slots__ = ("__dict__",)

    def __init__(self, obj):
        self.obj = obj
        self.hash = hash((type(obj), id(obj)))

    @functools.cached_property
    def _cache(self) -> pa.Table:
        return self.obj.to_table()

    def to_frame(self):
        return self._cache.to_pandas()

    def to_pyarrow(self, schema: Schema) -> pa.Table:
        return self._cache

    def to_pyarrow_lazy(self):
        return self.obj

    def to_polars(self, schema: Schema) -> pl.DataFrame:
        import polars as pl

        from ibis.formats.polars import PolarsData

        df = pl.from_arrow(self._cache)
        return PolarsData.convert_table(df, schema)


'''
if "class PyArrowDatasetProxy" not in text:
    if anchor not in text:
        raise RuntimeError("pyarrow.py insertion point not found")
    text = text.replace(anchor, addition + anchor)
pyarrow.write_text(text)

duckdb = Path("ibis/backends/duckdb/__init__.py")
text = duckdb.read_text()
old = '''    def _register_in_memory_table(self, op: ops.InMemoryTable) -> None:
        self.con.register(op.name, op.data.to_pyarrow(op.schema))
'''
new = '''    def _register_in_memory_table(self, op: ops.InMemoryTable) -> None:
        try:
            obj = op.data.to_pyarrow_lazy()
        except AttributeError:
            obj = op.data.to_pyarrow(op.schema)
        self.con.register(op.name, obj)
'''
if old in text:
    duckdb.write_text(text.replace(old, new))
elif new not in text:
    raise RuntimeError("DuckDB registration insertion point not found")

test_client = Path("ibis/backends/tests/test_client.py")
text = test_client.read_text()
old = '        param(\n            lambda: ds.dataset(pa.table({"a": ["a"], "b": [1]})),\n            "df_arrow_dataset",\n            marks=[\n                pytest.mark.notimpl(\n                    [\n                        "bigquery",\n                        "clickhouse",\n                        "duckdb",\n                        "exasol",\n'
new = '        param(\n            lambda: ds.dataset(pa.table({"a": ["a"], "b": [1]})),\n            "df_arrow_dataset",\n            marks=[\n                pytest.mark.notimpl(\n                    [\n                        "bigquery",\n                        "clickhouse",\n                        "exasol",\n'
if old in text:
    test_client.write_text(text.replace(old, new))
elif new not in text:
    raise RuntimeError("Dataset test marker insertion point not found")
PY
