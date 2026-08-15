Add an overview report.

`src/report.mjs` already reports individual facts about a module. Add a function

    overview(root)

which returns an object with these keys, for one module:

    imports      the imported names, in source order
    identifiers  the identifier names, in source order
    declares     how many declarations there are
    blocks       how many blocks there are
    depth        the depth of the deepest node, counting the root as zero
    lines        the largest line number in the module, or 0 if there is none

Each value must equal what the existing report function for that fact returns for
the same module. A module with nothing in it gives empty lists, zero counts, zero
depth and zero lines.

Export `overview` from the package entry point. Keep the existing functions
unchanged and the existing tests passing.
