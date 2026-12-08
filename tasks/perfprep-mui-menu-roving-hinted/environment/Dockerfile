FROM node:22
ENV TASK_WORKSPACE=/workspace
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 git ca-certificates curl && rm -rf /var/lib/apt/lists/*
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/material-ui
