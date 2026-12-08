Work in `/root/lodash`.

Add iteratee-aware variants of `difference`, `intersection`, `pullAll`, `union`, and `xor`: `differenceBy`, `intersectionBy`, `pullAllBy`, `unionBy`, and `xorBy`.

Each new method must:

- accept either a function or any supported Lodash iteratee shorthand;
- compare elements using the criterion produced by that iteratee;
- preserve the original input elements in returned arrays rather than returning transformed criteria;
- follow the ordering and duplicate-handling behavior of its corresponding non-`By` method;
- support the same array argument conventions as its corresponding method.

`pullAllBy` must mutate and return its input array, matching `pullAll`'s mutation behavior.

Also expose `isArrayLikeObject(value)`, which returns `true` only when a value is both object-like and array-like. For example, arrays and array-like objects should pass, while strings, functions, and `null` should not.

Export the new methods through the normal Lodash API and keep the existing test and lint workflows working.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
