FROM swift:6.1-jammy
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates python3 && rm -rf /var/lib/apt/lists/*
ENV SWIFTCI_USE_LOCAL_DEPS=1
WORKDIR /workspace
COPY setup.sh /tmp/setup.sh
RUN chmod +x /tmp/setup.sh && /tmp/setup.sh && rm /tmp/setup.sh
WORKDIR /workspace/repo
