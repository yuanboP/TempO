Add a batch proof to the proof module.

`platen.proof` can already describe where one document's fields will print, say
whether every field of a document has a frame, and list a document's field names.
Add a function

    describe_all(documents)

which returns a list of dicts, one per document, in the order the documents were
given -- each exactly what `describe(document)` returns for that document.

Documents may name different templates, and many documents usually name the same
one. An empty list returns an empty list. A document naming a template nothing has
registered raises `UnknownTemplate`.

Keep the existing functions unchanged and the existing test suite passing.
