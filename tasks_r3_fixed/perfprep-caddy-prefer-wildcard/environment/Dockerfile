FROM golang:1.23-bookworm
WORKDIR /root
RUN apt-get update && apt-get install -y --no-install-recommends python3 patch git ca-certificates curl && rm -rf /var/lib/apt/lists/*
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /app
