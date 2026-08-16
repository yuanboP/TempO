FROM python:3.11-bookworm
WORKDIR /root
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates curl patch && rm -rf /var/lib/apt/lists/*
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/ansible
