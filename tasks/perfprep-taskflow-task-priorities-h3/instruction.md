Add opt-in execution priorities to Taskflow tasks.

Define `tf::TaskPriority` with the levels `HIGH`, `NORMAL`, and `LOW` in that order. Add these methods to `tf::Task`:

- `Task& priority(TaskPriority)`
- `TaskPriority priority() const`

When `TF_ENABLE_TASK_PRIORITY` is defined, a worker must select ready higher-priority tasks before ready lower-priority tasks. Priority assignments must survive repeated executions of the same taskflow, and changing a task's priority through its handle before a later execution must take effect. A task with no explicit assignment has `HIGH` priority.

When `TF_ENABLE_TASK_PRIORITY` is not defined, setting a priority is a no-op, querying it returns `HIGH`, and existing scheduling behavior remains unchanged.

Add a CMake option named `TF_ENABLE_TASK_PRIORITY`, defaulting to `OFF`, that propagates the definition to consumers of the Taskflow target when enabled.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
