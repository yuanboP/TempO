# Draft outline in the report

`loom.report` can already describe a draft in a single line. The workshop
also wants to see the shape of a draft: the whole block tree written out.

Add `outline(draft)` to `loom/report.py`. It returns a list of strings, one
string per block in the draft, parents before their children (a block's line
comes before the lines of everything underneath it).

Each line is built as:

    "  " * depth + label + " " + str(span) + "/" + str(draft.width)

* `depth` is 0 for the draft's root block, 1 for its children, and so on.
* `label` is the block's tag as `loom.blocks.label` writes it: `motif:<name>`
  for a `Motif`, `band` for a `Band`, `repeat*<times>` for a `Repeat`, and
  `mirror` for a `Mirror`.
* `span` is that block's warp span.
* When the block's span is greater than `draft.width`, the line ends with a
  space and an exclamation mark.

For `drafts.twill()`, whose loom is 40 threads wide, `outline` returns:

    band 28/40
      motif:selvage 2/40
      mirror 24/40
        repeat*3 12/40
          motif:twill 4/40
      motif:selvage 2/40

and with the same draft cut down to a 20 thread loom:

    band 28/20 !
      motif:selvage 2/20
      mirror 24/20 !
        repeat*3 12/20
          motif:twill 4/20
      motif:selvage 2/20

Leave `summary` and `notes` as they are.
