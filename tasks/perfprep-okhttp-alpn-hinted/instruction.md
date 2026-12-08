Add support for negotiating HTTP/2 connections on OpenJDK 8 using Jetty ALPN. Configure the Maven build and test runtime to use ALPN on JDK 8 and NPN on JDK 7, while retaining NPN compatibility for peers that still require it.

The repository is prepared with JDK 7, JDK 8, Maven, and all required dependencies available offline. Run `source ../.task-tools/env.sh` from the repository to select the default JDK 7 toolchain; the JDK 8 installation is available at `../.task-tools/jdk8` for checking the JDK 8 Maven profile.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
