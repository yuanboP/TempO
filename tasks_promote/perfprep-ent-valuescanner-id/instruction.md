Work in `/workspace/ent`. The pinned Go toolchain is available at `/workspace/.tools/go/bin` if it is not already on `PATH`.

Ent currently rejects `field.ValueScanner` on a user-defined ID field. Update SQL code generation so schema authors can attach an external `ValueScanner` to entity ID fields and generated clients consistently use that conversion for generated create and bulk-create operations, reads, ID predicates, updates, deletes, and edge loading. Generated code using such IDs must compile and behave correctly, while existing ID types and non-SQL storage generation remain supported.
