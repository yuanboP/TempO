Extend `CLUSTER SLOT-STATS` so that, when `cluster-slot-stats-enabled` is enabled, every returned slot includes a `memory-bytes` metric equal to the exact memory used by keys in that slot.

Keep the value correct for all core Redis value types as keys are created, changed, deleted, expired, loaded from RDB, migrated between cluster nodes, and actively defragmented. Add `memory-bytes` as a supported `ORDERBY` metric and update the command metadata/schema accordingly.
