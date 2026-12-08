Add support for negotiating HTTP/2 connections on OpenJDK 8 using Jetty ALPN. Configure the Maven build and test runtime to use ALPN on JDK 8 and NPN on JDK 7, while retaining NPN compatibility for peers that still require it.

The repository is prepared with JDK 7, JDK 8, Maven, and all required dependencies available offline. Run `source ../.task-tools/env.sh` from the repository to select the default JDK 7 toolchain; the JDK 8 installation is available at `../.task-tools/jdk8` for checking the JDK 8 Maven profile.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
