# Add required packages while creating a project

Add a repeatable `--require` option to Composer's `create-project` command. Each value is a package name with an optional version constraint in the form `vendor/package:constraint`; when no constraint is supplied, use `*`.

The requested packages must be added to the new project's `composer.json` and installed as part of project creation. If the project contains a lock file, remove it so dependency resolution includes the newly requested packages. Support specifying `--require` multiple times, and document the option in the CLI documentation.
