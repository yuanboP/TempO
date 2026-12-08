# Import-map dependency declarations

Work in the SystemJS repository at `/workspace/systemjs`.

Add support for dependency declarations in SystemJS import maps. A top-level `depcache` object maps module URL keys to arrays of dependency specifiers. Resolve each key against the import map's base URL. When loading a module with a matching declaration, resolve every listed dependency relative to that module and begin loading it as part of the same module graph.

Multiple import maps must compose without discarding earlier declarations. Preserve all existing import-map behavior and keep both browser builds working.
