FROM python:3.12-bookworm
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true
WORKDIR /root
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
# The verifier oracle needs PyYAML to author .generate.yml fixtures.
RUN python -m pip install --disable-pip-version-check --no-cache-dir pyyaml
WORKDIR /app
