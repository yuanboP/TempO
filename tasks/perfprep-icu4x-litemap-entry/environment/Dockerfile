# icu4x LiteMap Entry perf-prep task. The old flat task had no base image; the
# setup script installs the rustup 1.84.0 toolchain itself, so we start from an
# official Rust image that already provides cargo, rustup, git, curl and a C
# toolchain.
FROM rust:1.84-bookworm
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/icu4x
