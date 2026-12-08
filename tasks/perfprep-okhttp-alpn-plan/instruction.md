You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Add support for negotiating HTTP/2 connections on OpenJDK 8 using Jetty ALPN. Configure the Maven build and test runtime to use ALPN on JDK 8 and NPN on JDK 7, while retaining NPN compatibility for peers that still require it.

The repository is prepared with JDK 7, JDK 8, Maven, and all required dependencies available offline. Run `source ../.task-tools/env.sh` from the repository to select the default JDK 7 toolchain; the JDK 8 installation is available at `../.task-tools/jdk8` for checking the JDK 8 Maven profile.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.