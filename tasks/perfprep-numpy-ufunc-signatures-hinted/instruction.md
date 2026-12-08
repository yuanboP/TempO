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

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
