# Ignore unreachable repositories during audits

Add an `--ignore-unreachable` option to the `audit` command so audits can continue when a package repository is unavailable or returns a non-successful HTTP response.

When the option is enabled, retain and report advisories returned by reachable repositories and include the failures from unreachable repositories in both human-readable and JSON audit output. Without the option, preserve the existing behavior of propagating repository transport failures.
