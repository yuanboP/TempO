You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Add per-property style directives to Svelte elements.

Support `style:property={expression}`, quoted literal values, and shorthand `style:property` syntax in both DOM and SSR output. Style directives must coexist correctly with ordinary `style` attributes and spread attributes, including CSS custom properties. Expression-backed values must update when component state changes.

Update the documentation and add appropriate parser, compiler, SSR, and DOM runtime coverage. Preserve existing behavior and keep the full test suite passing.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.