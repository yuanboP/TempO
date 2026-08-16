Work in `/workspace/cement`.

Add support for a `CEMENT_FRAMEWORK_LOG_FILE` environment variable. When it is set to a filesystem path, Cement's internal framework debug logs must be written to that file in addition to continuing to appear on the console.

This option must be additive only: it must not itself enable framework logging or change the existing switches and behavior that determine whether framework logging is enabled.
