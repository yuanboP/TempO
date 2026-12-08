Add a batch watch to the watch module.

`scriptorial.watch` can already fetch a repository's entry, say whether the repository
disagrees with the store, and report what a watcher would see. Add a function

    watch_batch(store, shelfmarks)

which returns the entry for each shelfmark, in the order given.

A shelfmark the store can already answer is answered from the store; anything else comes
from the repository and is then held in the store, so asking for the same shelfmark
twice in one call does not go out twice. A shelfmark nothing holds is left out of the
result entirely. An empty list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
