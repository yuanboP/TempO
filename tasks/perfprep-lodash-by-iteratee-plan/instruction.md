You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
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
Output ONLY the PLAN.md file. Do NOT modify any source files.