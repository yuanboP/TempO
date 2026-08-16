FROM python:3.12-bookworm
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates git && rm -rf /var/lib/apt/lists/*
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates build-essential && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://go.dev/dl/go1.23.4.linux-amd64.tar.gz | tar -C /usr/local -xz
ENV PATH=/usr/local/go/bin:$PATH
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /app
