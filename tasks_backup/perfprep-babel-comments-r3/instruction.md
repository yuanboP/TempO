Fix `@babel/parser` comment attachment so comments around operators, closing braces, trailing commas, imports and exports, and nested constructs attach to the correct leading, trailing, or inner AST node.

Preserve existing parser behavior outside comment placement and add or update parser fixtures as appropriate. The completed source must build successfully with the repository's existing toolchain.
