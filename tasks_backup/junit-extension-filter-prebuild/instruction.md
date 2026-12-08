Allow users to filter auto-detected JUnit Jupiter extensions by fully qualified class-name patterns.

Add the `junit.jupiter.extensions.autodetection.include` and `junit.jupiter.extensions.autodetection.exclude` configuration parameters. Each accepts a comma-separated list using JUnit's existing class-name pattern syntax. Apply includes before excludes so an exclusion wins when both match. Preserve the current include-all behavior when neither parameter is configured.

Document both parameters, add tests covering defaults and overlapping include/exclude patterns, and report filtered-out extensions with a single configuration-level log message.
