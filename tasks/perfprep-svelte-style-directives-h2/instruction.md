Add per-property style directives to Svelte elements.

Support `style:property={expression}`, quoted literal values, and shorthand `style:property` syntax in both DOM and SSR output. Style directives must coexist correctly with ordinary `style` attributes and spread attributes, including CSS custom properties. Expression-backed values must update when component state changes.

Update the documentation and add appropriate parser, compiler, SSR, and DOM runtime coverage. Preserve existing behavior and keep the full test suite passing.


---

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
