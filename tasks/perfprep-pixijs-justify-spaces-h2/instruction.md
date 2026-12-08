Bring PixiJS text layout closer to CSS behavior. Add justified alignment for Canvas Text and SplitText by distributing extra width between words without stretching the final line; support bitmap-text whiteSpace modes normal, pre, nowrap, pre-line, and pre-wrap; allow wrapping after hyphen, en-dash, em-dash, and soft-hyphen characters while keeping those characters with the preceding word; preserve mixed tagged-run styles; and correct dynamic bitmap-font sizing, kerning, glyph advance, padding, stroke, and drop-shadow behavior. Ensure font style, variant, and weight combinations render independently, and add or update unit and visual coverage.


---

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
