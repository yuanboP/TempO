Add a summary report.

`docproc.report` already reports individual facts about a document. Add a function

    summary(tree)

which returns a dict with these keys, for one document:

    "headings"   the heading text, in document order
    "headings_n" how many headings there are
    "texts_n"    how many text nodes there are
    "words"      how many whitespace-separated words the document holds
    "depth"      the depth of the deepest node, counting the root as zero
    "longest"    the longest single run of text

Each value must equal what the existing report function for that fact returns for
the same document. A document with nothing in it gives no headings, zero counts, a
depth of zero and an empty longest run.

Export `summary` from `docproc.report`. Keep the existing functions unchanged and
the existing test suite passing.
