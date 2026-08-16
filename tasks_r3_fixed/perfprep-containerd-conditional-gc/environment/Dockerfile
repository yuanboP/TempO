# Go (containerd) task. setup.sh installs its own toolchain deps via apt,
# downloads Go 1.26.2, clones containerd at the pinned pre-fix SHA, strips
# .git, warms the module cache, runs the metadata test package once, and
# builds binaries. The oracle exercises the Bolt metadata GC via `go test`
# only; no running containerd daemon (and no docker-in-docker) is required.
FROM debian:12-slim
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git patch bash && rm -rf /var/lib/apt/lists/*
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/containerd
