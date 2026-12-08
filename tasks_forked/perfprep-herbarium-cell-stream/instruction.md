## Read the scanner's cell stream into records

The sheet scanner in the digitisation room no longer hands us one sheet at a
time. It emits cells as it recognises them, as `(sheet_id, caption, text)`
triples, and because it works its way across a whole tray of sheets the triples
belonging to different sheets come out interleaved.

Add `transcribe_stream(schema, cells)` to `herbarium/transcribe.py`. It takes a
`SheetSchema` and an iterable of `(sheet_id, caption, text)` triples and returns
a list of `(sheet_id, record)` pairs.

Behaviour:

- Sheets appear in the order their first cell arrived.
- Every record covers the whole schema; slots that no cell touched keep the
  empty value `blank_record` gives them.
- A cell's text is read for its slot the way `transcribe_sheet` reads it.
- Captions are matched the way they are matched everywhere else in the package:
  a slot's current caption or any of its aliases, folded.
- The scanner sometimes re-reads a box on a second pass over the tray. When two
  cells name the same plain slot of the same sheet, the later one wins and
  replaces what was there. Unlike a single sheet, this is not an error.
- Repeatable slots keep every value they are given, in arrival order.
- A caption that no slot answers to raises `UnknownCaption`.
- An empty stream returns an empty list.
