FROM ubuntu:24.04
ENV CARGO_HOME=/root/.cargo
ENV RUSTUP_HOME=/root/.rustup
ENV PATH=/root/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
ENV REQWEST_REPO_DIR=/workspace/reqwest
ENV REQWEST_BASELINE_DIR=/opt/reqwest-baseline
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/reqwest
