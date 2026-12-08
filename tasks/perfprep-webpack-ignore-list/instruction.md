Work in `/workspace/webpack`.

Add an `ignoreList` option to `SourceMapDevToolPlugin` and `EvalSourceMapDevToolPlugin`. The option must accept the same rule forms as the plugins' existing matching options: a string, a regular expression, a predicate function, or an array containing those rule forms. Reject unsupported option values with a clear validation error.

For every generated source map, set its `ignoreList` field to the zero-based indices of final generated source names that match the configured rule. Matching must use the final names written to the map's `sources` array. Non-matching sources must not be included. Support both ordinary source-map assets and eval source maps.

Expose the option in the package's public TypeScript declarations and add tests covering matching and non-matching modules for both plugins and all accepted rule forms. Preserve existing source-map naming and duplicate-name behavior.
