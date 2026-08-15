Add the inverted view to the file watcher.

`Registry` holds the registered watchers and can report their names and patterns.
Add a method

    matchedPaths(paths)

which takes an array of changed paths and returns an object mapping every
registered watcher's name to the array of paths it matches, in the order the paths
were given.

Every registered watcher gets an entry, with an empty array where it matched
nothing. A path that matches several watchers appears under each of them. An empty
path list gives every watcher an empty array.

Keep the existing methods unchanged and the existing tests passing.
