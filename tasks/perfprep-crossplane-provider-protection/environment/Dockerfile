# Go / Kubernetes (crossplane) task. No prebuilt image existed for the flat task;
# setup.sh downloads its own Go toolchain and envtest binaries, so a plain Debian
# base with apt (for `apt download etcd-server`), curl, git, and python3 suffices.
# NOTE: apt lists are intentionally NOT removed because setup.sh runs
# `apt download etcd-server` at build time and needs the package index.
FROM debian:12
RUN apt-get update && apt-get install -y --no-install-recommends \
    git ca-certificates curl python3 tar
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/crossplane
