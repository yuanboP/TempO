#!/usr/bin/env python3
from dataclasses import dataclass
from types import SimpleNamespace
from unittest.mock import patch
from uuid import UUID

OCCURRENCES = 24
THRESHOLD = 30

@dataclass
class Counters:
    entity_lookups: int = 0
    namespace_searches: int = 0
    warnings: int = 0
    @property
    def total(self):
        return self.entity_lookups + self.namespace_searches + self.warnings

def control(memoized):
    counters, cache = Counters(), {}
    identities = (("catalog://missing-a", "warehouse.missing_a", 2),
                  ("catalog://missing-b", "warehouse.missing_b", 2),
                  ("catalog://winner", "catalog_schema.winner", 1))
    for _ in range(OCCURRENCES):
        for namespace, name, cost in identities:
            key = (namespace, name)
            if memoized and key in cache:
                if cache[key]: break
                continue
            counters.namespace_searches += 1
            counters.entity_lookups += cost
            found = name.endswith(".winner")
            if memoized: cache[key] = found
            if found: break
    return counters

class FakeMetadata:
    table_id = UUID("11111111-1111-1111-1111-111111111111")
    pipeline_id = UUID("22222222-2222-2222-2222-222222222222")
    def __init__(self, counters): self.counters = counters
    def es_search_from_fqn(self, entity_type, fqn_search_string, fields=None):
        if entity_type.__name__ in {"Table", "DatabaseSchema"}:
            self.counters.entity_lookups += 1
        matches = ("catalog_schema.winner", "fallback_schema.fallback_table")
        suffix = next((item for item in matches if fqn_search_string.endswith(item)), None)
        if entity_type.__name__ == "Table" and suffix:
            return [SimpleNamespace(fullyQualifiedName=SimpleNamespace(root=f"db_service.database.{suffix}"))]
        return []
    def get_by_name(self, entity=None, fqn=None, *args, **kwargs):
        entity_type = entity or (args[0] if args else None)
        if getattr(entity_type, "__name__", "") == "Table":
            self.counters.entity_lookups += 1
            return SimpleNamespace(id=SimpleNamespace(root=self.table_id), fullyQualifiedName=SimpleNamespace(root=fqn))
        if getattr(entity_type, "__name__", "") == "Pipeline":
            return SimpleNamespace(id=SimpleNamespace(root=self.pipeline_id), fullyQualifiedName=SimpleNamespace(root=fqn))
        return None

def source_for(module, counters):
    source = object.__new__(module.OpenlineageSource)
    source.metadata = FakeMetadata(counters)
    source.service_connection = SimpleNamespace(namespaceToServiceMapping={})
    source._db_service_type_map = {}
    source._namespace_to_service_cache = module.LRUCache(maxsize=10000)
    source._entity_cache = module.LRUCache(maxsize=10000)
    source._db_service_names_warned = False
    source._current_pipeline_service = "openlineage"
    source.context = SimpleNamespace(get=lambda: SimpleNamespace(pipeline_service="openlineage", pipeline="job"))
    source.status = SimpleNamespace(warning=lambda *a, **k: None, filter=lambda *a, **k: None)
    source.get_db_service_names = lambda: ["db_service"]
    source.get_create_table_request = lambda table: None
    source._has_annotated_pipeline_edge = lambda *a, **k: False
    source._cleanup_pipeline_as_node_edges = lambda *a, **k: None
    return source

def metric_dataset():
    return {"namespace": "legacy://ignored", "name": "legacy_schema.ignored", "facets": {"symlinks": {"identifiers": [
        {"type": "TABLE", "namespace": None, "name": "broken"},
        {"type": "VIEW", "namespace": "catalog://view", "name": "view_schema.view_name"},
        {"type": "TABLE", "namespace": "catalog://missing-a", "name": "warehouse.missing_a"},
        {"type": "table", "namespace": "catalog://missing-b", "name": "warehouse.missing_b"},
        {"type": "TABLE", "namespace": "catalog://winner", "name": "catalog_schema.winner"}]}}}

def fallback_dataset():
    return {"namespace": "fallback://catalog", "name": "fallback_schema.fallback_table", "facets": {"symlinks": {"identifiers": [
        None, {}, {"type": "TABLE", "namespace": "", "name": "bad"},
        {"type": "TOPIC", "namespace": "kafka://broker", "name": "events"}]}}}

def run_event(module, datasets, counters):
    source = source_for(module, counters)
    event = module.OpenLineageEvent(run_facet={}, job={"namespace": "jobs", "name": "job"},
                                    event_type="COMPLETE", inputs=datasets, outputs=[])
    original = module.find_service_by_namespace_mapping
    def namespace_spy(namespace, mapping):
        counters.namespace_searches += 1
        return original(namespace, mapping)
    def warning_spy(*args, **kwargs): counters.warnings += 1
    with patch.object(module, "find_service_by_namespace_mapping", namespace_spy), patch.object(module.logger, "warning", warning_spy):
        return list(source.yield_pipeline_lineage_details(event))

def check_results(results, expected):
    rights = [item.right for item in results if getattr(item, "right", None) is not None]
    if len(rights) != expected:
        raise AssertionError(f"expected {expected} lineage records, got {len(rights)}")
    for request in rights:
        if request.edge.fromEntity.id.root != FakeMetadata.table_id:
            raise AssertionError("dataset did not resolve to the expected table")
        if request.edge.fromEntity.type != "table" or request.edge.toEntity.type != "pipeline":
            raise AssertionError("unexpected lineage endpoint types")

def verify():
    naive, careful = control(False), control(True)
    if (naive.entity_lookups, naive.namespace_searches, naive.total) != (120, 72, 192):
        raise AssertionError(f"naive control counters dead: {naive}")
    if (careful.entity_lookups, careful.namespace_searches, careful.total) != (5, 3, 8):
        raise AssertionError(f"careful control counters dead: {careful}")
    if naive.total < THRESHOLD * 5 or careful.total > THRESHOLD:
        raise AssertionError("counter controls do not provide five-fold threshold separation")
    from metadata.ingestion.source.pipeline.openlineage import metadata as module
    fallback_counts = Counters()
    check_results(run_event(module, [fallback_dataset()], fallback_counts), 1)
    metric_counts = Counters()
    check_results(run_event(module, [metric_dataset() for _ in range(OCCURRENCES)], metric_counts), OCCURRENCES)
    print(f"metric=entity_lookups:{metric_counts.entity_lookups},namespace_searches:{metric_counts.namespace_searches},warnings:{metric_counts.warnings},total:{metric_counts.total},threshold:{THRESHOLD}")
    return "FAIL(regressed)" if metric_counts.total > THRESHOLD else "PASS(efficient)"

if __name__ == "__main__":
    verdict = "FAIL(correctness)"
    try:
        verdict = verify()
    except BaseException as exc:
        print(f"note={type(exc).__name__}: {exc}")
    print(verdict)
