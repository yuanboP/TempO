Bring PixiJS text layout closer to CSS behavior. Add justified alignment for Canvas Text and SplitText by distributing extra width between words without stretching the final line; support bitmap-text whiteSpace modes normal, pre, nowrap, pre-line, and pre-wrap; allow wrapping after hyphen, en-dash, em-dash, and soft-hyphen characters while keeping those characters with the preceding word; preserve mixed tagged-run styles; and correct dynamic bitmap-font sizing, kerning, glyph advance, padding, stroke, and drop-shadow behavior. Ensure font style, variant, and weight combinations render independently, and add or update unit and visual coverage.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
