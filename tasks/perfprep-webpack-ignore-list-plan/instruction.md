You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Work in `/workspace/webpack`.

Add an `ignoreList` option to `SourceMapDevToolPlugin` and `EvalSourceMapDevToolPlugin`. The option must accept the same rule forms as the plugins' existing matching options: a string, a regular expression, a predicate function, or an array containing those rule forms. Reject unsupported option values with a clear validation error.

For every generated source map, set its `ignoreList` field to the zero-based indices of final generated source names that match the configured rule. Matching must use the final names written to the map's `sources` array. Non-matching sources must not be included. Support both ordinary source-map assets and eval source maps.

Expose the option in the package's public TypeScript declarations and add tests covering matching and non-matching modules for both plugins and all accepted rule forms. Preserve existing source-map naming and duplicate-name behavior.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.