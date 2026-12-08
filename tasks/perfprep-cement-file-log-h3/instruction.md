Add optional file output for Cement framework logging in `/app/cement`.

When `CEMENT_FRAMEWORK_LOG_FILE` names a path, `MinimalLogger` must send framework log records to that file as well as to the existing console output. The existing `CEMENT_LOG` and debug switches must remain responsible for enabling framework logging. Leave behavior unchanged when `CEMENT_FRAMEWORK_LOG_FILE` is unset, and do not add any runtime dependencies.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
