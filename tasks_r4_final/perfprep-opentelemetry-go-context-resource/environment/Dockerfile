FROM debian:bookworm
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates git ca-certificates curl git && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://go.dev/dl/go1.23.4.linux-amd64.tar.gz | tar -C /usr/local -xz
ENV PATH=/usr/local/go/bin:$PATH
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/opentelemetry-go
