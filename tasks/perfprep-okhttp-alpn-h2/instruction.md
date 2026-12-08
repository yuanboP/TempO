Add support for negotiating HTTP/2 connections on OpenJDK 8 using Jetty ALPN. Configure the Maven build and test runtime to use ALPN on JDK 8 and NPN on JDK 7, while retaining NPN compatibility for peers that still require it.

The repository is prepared with JDK 7, JDK 8, Maven, and all required dependencies available offline. Run `source ../.task-tools/env.sh` from the repository to select the default JDK 7 toolchain; the JDK 8 installation is available at `../.task-tools/jdk8` for checking the JDK 8 Maven profile.


---

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
