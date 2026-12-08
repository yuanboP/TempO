Update the Python OpenLineage ingestion connector so datasets can be resolved from catalog table identities supplied in the standard `facets.symlinks.identifiers` facet.

For every input and output dataset:

- consider each identifier whose `type` is `TABLE` and that has non-empty string `namespace` and `name` fields;
- resolve an identifier using its own namespace together with its own name, in facet order, and use the first identifier that matches an existing OpenMetadata table;
- if no valid catalog table identifier resolves, preserve the existing behavior by falling back to the dataset's top-level `namespace` and `name`;
- ignore malformed identifiers and identifiers for other entity types without aborting processing of the event.

Apply the behavior consistently wherever the connector resolves dataset tables for table lineage and column lineage. Existing Kafka topic handling and events without usable symlink identities must continue to work.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
