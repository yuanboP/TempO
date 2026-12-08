You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Work in `/app/numpy` and implement accurate per-instance introspection signatures for NumPy ufuncs.

Make `inspect.signature` return a signature that reflects each ufunc instance:

- Represent all input operands as positional-only parameters.
- Include `out` as a positional-or-keyword parameter, defaulting to `None` for a single-output ufunc and to a tuple of `None` values for a multi-output ufunc.
- For ordinary ufuncs, expose the keyword-only `where` option.
- For generalized ufuncs, expose the keyword-only `axes`, `axis`, and `keepdims` options.
- Include the common keyword-only `casting`, `order`, `dtype`, `subok`, and `signature` options with their normal defaults.
- Cover ordinary, multi-output, and generalized ufuncs.
- Ensure the `numpy.ufunc` class itself does not advertise an instance-specific signature.

Use the existing NumPy test infrastructure to verify the implementation. In particular, the relevant test files are `numpy/_core/tests/test_ufunc.py` and `numpy/_core/tests/test_umath.py`.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.