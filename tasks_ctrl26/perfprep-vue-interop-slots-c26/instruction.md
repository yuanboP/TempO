# VDOM-to-Vapor slot stability

Work in `/workspace/vue-core`.

Fix VDOM-to-Vapor slot handling so that when a VDOM parent rerenders because an unrelated prop changes, Vapor descendants receiving the same raw slot functions continue to see those slots as unchanged.

Slot content must still update from its reactive dependencies, and each slot must execute with its VDOM owner's rendering and injection context. Add focused regression coverage for the behavior.
