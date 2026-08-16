# JVM/sbt (Play Framework 2.x-era) task. setup.sh installs the sbt 0.13.13
# launcher, clones playframework at the pinned pre-fix SHA, warms the Ivy
# cache by compiling the Play project (main + test), and strips .git. The
# oracle re-runs sbt offline against that cache; patch is used by the
# reference solution.
FROM eclipse-temurin:8-jdk
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/playframework
