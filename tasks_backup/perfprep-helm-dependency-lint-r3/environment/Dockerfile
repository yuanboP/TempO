FROM python:3.11
# helm is a Go project but python:3.11 ships no Go toolchain; install one (helm@bd09f1f builds on go1.16)
# and persist PATH so both setup.sh (go mod download / make build) and the verifier resolve `go`.
ENV PATH="/usr/local/go/bin:${PATH}"
RUN curl -fsSL https://go.dev/dl/go1.16.15.linux-amd64.tar.gz -o /tmp/go.tgz \
    && tar -C /usr/local -xzf /tmp/go.tgz && rm /tmp/go.tgz
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /app
