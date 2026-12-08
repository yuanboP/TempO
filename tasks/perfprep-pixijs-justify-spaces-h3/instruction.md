Bring PixiJS text layout closer to CSS behavior. Add justified alignment for Canvas Text and SplitText by distributing extra width between words without stretching the final line; support bitmap-text whiteSpace modes normal, pre, nowrap, pre-line, and pre-wrap; allow wrapping after hyphen, en-dash, em-dash, and soft-hyphen characters while keeping those characters with the preceding word; preserve mixed tagged-run styles; and correct dynamic bitmap-font sizing, kerning, glyph advance, padding, stroke, and drop-shadow behavior. Ensure font style, variant, and weight combinations render independently, and add or update unit and visual coverage.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
