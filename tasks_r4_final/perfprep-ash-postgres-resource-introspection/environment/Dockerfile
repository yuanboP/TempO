FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates unzip erlang && rm -rf /var/lib/apt/lists/*
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates build-essential && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://github.com/elixir-lang/elixir/releases/download/v1.16.3/elixir-otp-25.zip -o /tmp/elixir.zip && unzip -q /tmp/elixir.zip -d /usr/local && rm /tmp/elixir.zip
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/ash_postgres
