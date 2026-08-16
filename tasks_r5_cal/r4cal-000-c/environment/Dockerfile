FROM swift:5.10.1-jammy

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends git ca-certificates \
 && rm -rf /var/lib/apt/lists/*

COPY setup.sh /tmp/setup.sh
RUN chmod +x /tmp/setup.sh \
 && /tmp/setup.sh \
 && rm -f /tmp/setup.sh \
 && git config --global --unset-all credential.helper || true

WORKDIR /workspace/repo
