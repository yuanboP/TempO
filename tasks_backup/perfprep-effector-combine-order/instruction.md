Work in `/app/effector`.

When one event updates several stores through `sample` and those stores feed `combine`, make the values observed from `sample` and `combine` deterministic according to declaration order.

- If all `sample` links are declared before the `combine`, observers should see only the final combined value.
- If the `combine` is declared before or between those links, observers should see the corresponding intermediate values in that same declaration order.
- Add regression tests covering all three declaration layouts.

Keep the existing public API and behavior outside this ordering fix unchanged.
