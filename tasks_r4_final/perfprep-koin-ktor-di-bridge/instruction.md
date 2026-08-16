Add Ktor 3.4 dependency-injection integration to the `koin-ktor` module in both directions.

Provide a public `org.koin.ktor.di.KoinDependencyMap` class with a constructor accepting `Koin` and implementing Ktor's `DependencyMap`, including named dependency lookup. Extend the Koin Ktor plugin configuration with a `bridge { ... }` block exposing `ktorToKoin()` and `koinToKtor()` options.

When `ktorToKoin()` is enabled, dependencies declared in Koin modules must be available through Ktor's `by dependencies` delegate. When `koinToKtor()` is enabled, dependencies declared in Ktor's `dependencies { ... }` block must be available through Koin's existing `inject()` delegate. Existing Koin Ktor behavior must continue to work.
