You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Bring PixiJS text layout closer to CSS behavior. Add justified alignment for Canvas Text and SplitText by distributing extra width between words without stretching the final line; support bitmap-text whiteSpace modes normal, pre, nowrap, pre-line, and pre-wrap; allow wrapping after hyphen, en-dash, em-dash, and soft-hyphen characters while keeping those characters with the preceding word; preserve mixed tagged-run styles; and correct dynamic bitmap-font sizing, kerning, glyph advance, padding, stroke, and drop-shadow behavior. Ensure font style, variant, and weight combinations render independently, and add or update unit and visual coverage.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.