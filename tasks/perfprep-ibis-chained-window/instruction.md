Work in `/app/ibis`.

Make chained windowing work. An analytic or reduction expression that already carries a window must accept a later `over(...)` call and combine compatible partitioning, ordering, and frame settings from both windows.

Carry forward a boundary when only one window supplies it. If both windows supply incompatible start or end boundaries, raise a clear Ibis expression error that identifies the conflict. The behavior must work both for direct `Value.over(...)` calls and when expressions are windowized through `GroupedTable` operations.

Preserve the existing public API and update the relevant window-function tests for the new behavior.
