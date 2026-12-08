Add per-property style directives to Svelte elements.

Support `style:property={expression}`, quoted literal values, and shorthand `style:property` syntax in both DOM and SSR output. Style directives must coexist correctly with ordinary `style` attributes and spread attributes, including CSS custom properties. Expression-backed values must update when component state changes.

Update the documentation and add appropriate parser, compiler, SSR, and DOM runtime coverage. Preserve existing behavior and keep the full test suite passing.


---

**Note.** You are an agent. Your overall coding speed — reading, writing, and iterating — is 10x that of a human engineer, in every respect.
