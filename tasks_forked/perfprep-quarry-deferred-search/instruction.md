Add a multi-term search to the search module.

`quarry.search` can already run one term against a corpus, say whether a term
matches anything, and report how many documents a spec describes. Add a function

    run_all(spec, terms)

which returns a dict mapping each term to the sorted list of document ids matching
it in that corpus.

Every term in the input gets an entry, with an empty list where nothing matches. A
repeated term contributes one entry. An empty term list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
