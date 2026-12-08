Make Stage 3 `@computed` decorators work correctly across class inheritance.

A subclass must be able to override a decorated computed getter and call `super` from that getter without a cycle error. Each class level's getter must remain its own reactive computation and update correctly when observable state changes in both two-level and three-level inheritance chains.

Preserve interoperability with `makeObservable`, and add focused regression tests for inherited overrides, `super` calls, reactivity at every level, and a three-level hierarchy.
