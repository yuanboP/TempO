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

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
