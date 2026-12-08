FROM python:3.9-bullseye
WORKDIR /root
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates curl && rm -rf /var/lib/apt/lists/*
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/shapely
