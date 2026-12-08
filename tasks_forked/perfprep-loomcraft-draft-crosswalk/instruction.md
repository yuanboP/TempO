## Line a studio's drafts up with the archive

`loomcraft.concordance` can already say which canonical forms two collections
have in common, and which local drafts the archive has never seen. What it
cannot say is *which* archive drafts a particular local draft lines up with,
which is what a weaver actually wants when returning a borrowed folder.

Add `crosswalk(local, archive)` to `loomcraft/concordance.py`.

`local` and `archive` are each an iterable of `Draft`. A local draft
corresponds to an archive draft when the two have the same canonical form.

Return a list of `(draft, matches)` pairs:

- one pair per local draft that has at least one correspondence in `archive`;
- local drafts with no correspondence are left out entirely;
- pairs appear in the order the local drafts were given;
- `matches` is a tuple of the corresponding archive drafts, in the order they
  appear in `archive`;
- if the same draft appears twice in `local`, it produces two pairs;
- if two archive drafts correspond to one local draft, both appear in that
  local draft's `matches`;
- either collection being empty gives `[]`.

Example: with `local = [rosepath, birdseye]` and
`archive = [birdseye_relabelled, monks_belt, birdseye]`, the result is
`[(birdseye, (birdseye_relabelled, birdseye))]` -- rosepath is dropped because
the archive holds nothing that weaves the same cloth.
