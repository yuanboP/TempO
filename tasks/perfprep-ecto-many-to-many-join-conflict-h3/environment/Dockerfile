FROM elixir:1.16
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates build-essential && rm -rf /var/lib/apt/lists/*
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN HARBOR_WORKDIR=/repo bash /root/setup.sh
WORKDIR /repo
