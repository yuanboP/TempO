Update `ast-grep outline` text output to mark overloaded names.

In the `names` view and in member summaries shown by the `digest` view, repeated names in the same symbol-type group must be emitted once with a ` ×N` suffix, where `N` is the number of occurrences. For example, two methods named `parse` should render as `parse ×2`.

Keep the first occurrence's position in the group. If duplicate entries carry different import/export/public styling flags, the displayed entry must retain every applicable emphasis. Names in different symbol-type groups are independent and must not be combined.

The `signatures` and `expanded` views must continue to show every entry separately. Structured JSON output must remain unchanged.
