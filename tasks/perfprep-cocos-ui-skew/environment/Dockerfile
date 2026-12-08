FROM node:18
# The Cocos engine TS bundling step is heap-heavy; give V8 more room on hosts
# that have the RAM (e.g. the Modal environment build). On small local Docker
# VMs (<4 GB) this step can still OOM -- that is a host resource limit.
ENV NODE_OPTIONS=--max-old-space-size=4096
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 git ca-certificates curl && rm -rf /var/lib/apt/lists/*
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh /workspace/cocos-engine
WORKDIR /workspace/cocos-engine
