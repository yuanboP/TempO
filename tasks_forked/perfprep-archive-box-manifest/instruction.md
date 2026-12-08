## Box manifest

When a box leaves the vault the carrier signs for a manifest: one line per
folio, in the order the box lists them, so the receiving repository can check
the box against it on arrival.

`vaultworks.drafting` already drafts the condition report, the transfer note
and the seat list for a box, and it can describe one folio on its own. It
cannot yet draft the manifest.

Add `draft_manifest(box)` to `vaultworks/drafting.py`.

* It takes a `catalog.Box` and returns a `list`.
* The list holds one entry per reference in `box.refs`, in `box.refs` order.
  If a reference appears twice in a box it appears twice in the manifest.
* Each entry is the same mapping `describe_folio` returns for that reference:
  `ref`, `shelf`, `title`, `leaves` and `condition`, read off the shelves
  rather than copied out of the register by hand.
* A box with no references drafts an empty manifest.
* An entry naming a reference that is not seated where the register says it is
  must not be invented; let the shelf's own error surface.

The existing paperwork routines keep working exactly as they do today.
